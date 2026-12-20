# ============================================================================
# Import
# ============================================================================
# Backend functions
from .core import *

# GUI packages
import napari
import napari.layers
import napari.viewer

import magicgui
from magicgui.widgets import Container, Label
from magicclass.widgets import ScrollableContainer
from napari.utils.notifications import show_info


# ============================================================================
# GUI widgets
# ============================================================================
# Widget 1
# Raw image + AF reference channels -> AF score
@magicgui.magic_factory(
    auto_call=False,
    image_layer={"label": "Input Image"},
    af_reference_channels={
        "widget_type": "LineEdit",
        "label": "AF channel index",
        "value": "ex; 1, 2, 3",
    },
    call_button="1. Calc AF score",
)   
def widget_1(
    viewer: "napari.viewer.Viewer",
    image_layer: "napari.layers.Image",
    af_reference_channels: str,
):
    # Input streaming
    af_reference_channels = [int(x) for x in af_reference_channels.split(',')]

    show_info(f"Processing '{image_layer.name}' on channels: {af_reference_channels}")
    print(f"Channels: {af_reference_channels}")

    # Calculate AF score
    new_image_data = calculate_af_score(image_layer.data, af_reference_channels)
    new_layer = viewer.add_image(
        new_image_data,
        name="AF score",
        colormap="magma"
    )
    show_info(f"Created new layer: {new_layer.name}")
    print(f"Created new layer: {new_layer.name}")
    return new_layer


# Widget 2
# AF score + threshold -> AF mask
@magicgui.magic_factory(
    auto_call=False,
    image_layer={"label": "AF score"},
    score_threshold={
        "widget_type": "FloatSpinBox",
        "min": 0.0,
        "max": 1.0,
        "step": 0.002,
        "label": "AF mask Threshold (τ)",
    },
    call_button="2. Generate AF mask",
)
def widget_2(
    viewer: "napari.viewer.Viewer",
    image_layer: "napari.layers.Image",
    score_threshold: float,
):
    show_info(f"AF mask threshold: {score_threshold}")
    print(score_threshold)

    af_mask = create_af_mask(image_layer.data, score_threshold)
    new_layer = viewer.add_image(
        af_mask,
        name=f"AF mask",
        colormap="gray"
    )
    show_info(f"Created new layer: {new_layer.name}")
    print(f"Created new layer: {new_layer.name}")
    return new_layer


# Widget 3
# raw image + AF mask + params -> AF object mask
@magicgui.magic_factory(
    auto_call=False,
    image={"label": "Raw Image"},
    af_mask={"label": "AF mask"},
    min_object_area={
        "widget_type": "SpinBox",
        "value": 10, # initial value
        "min": 0,
        "step": 1,
        "label": "min object size (β)",
    },
    af_overlap_threshold={
        "widget_type": "FloatSpinBox",
        "min": 0.0,
        "max": 1.0,
        "step": 0.002,
        "label": "Overlap ratio Threshold (α)",
    },
    excluded_channels={
        "widget_type": "LineEdit",
        "label": "Excluded channels",
        "value": "ex; 0, 1",
        "nullable": True,
    },
    call_button="3. Apply primary correction",
)
def widget_3(
    viewer: "napari.viewer.Viewer",
    image: "napari.layers.Image",
    af_mask: "napari.layers.Image",
    af_overlap_threshold: float,
    min_object_area: int,
    excluded_channels: str,
):
    # Initializing
    print(f"Input parameters:\t{af_overlap_threshold}, {min_object_area}, {excluded_channels}")
    show_info(f"Input parameters:\t{af_overlap_threshold}, {min_object_area}, {excluded_channels}")
    image = image.data
    af_mask = af_mask.data
    if excluded_channels:
        excluded_channels = [int(x) for x in excluded_channels.split(',')]
    else:
        excluded_channels = []

    # Calculation
    af_object_mask, primary_corrected_image = apply_primary_af_correction(
        image,
        af_mask,
        af_overlap_threshold,
        min_object_area,
        excluded_channels,
    )

    # Result allocation on napari
    new_layer_1 = viewer.add_image(
        af_object_mask,
        name=f"Correction mask",
        colormap="gray"
    )
    new_layer_2 = viewer.add_image(
        primary_corrected_image,
        name=f"Primary corrected",
        colormap="gray"
    )
    show_info(f"Created new layer: {new_layer_1.name}, {new_layer_2.name}")
    print(f"Created new layer: {new_layer_1.name}, {new_layer_2.name}")
    return new_layer_1, new_layer_2


# Widget 4
# raw image + AF object mask -> residual correction
@magicgui.magic_factory(
    auto_call=False,
    image={"label": "Raw Image"},
    af_object_mask={"label": "Correction mask"},
    primary_corrected_image={"label": "Primary corrected"},
    max_residual_distance={
        "widget_type": "SpinBox",
        "value": 5, # initial value
        "min": 0,
        "step": 1,
        "label": "max residual distance (d<sub>max</sub>)",
    },
    call_button="4. Residual correction",
)
def widget_4(
    viewer: "napari.viewer.Viewer",
    image: "napari.layers.Image",
    af_object_mask: "napari.layers.Image",
    primary_corrected_image: "napari.layers.Image",
    max_residual_distance: int,
):
    # Initializing
    image = image.data
    af_object_mask = af_object_mask.data
    primary_corrected_image = primary_corrected_image.data

    # Calculation
    estimated_residual_signal, residual_corrected_image = apply_residual_af_correction(
        image, af_object_mask, primary_corrected_image, max_residual_distance
    )

    # Add results to napari layer
    new_layer_1 = viewer.add_image(
        estimated_residual_signal,
        name=f"Estimated residual",
        colormap="gray"
    )
    new_layer_2 = viewer.add_image(
        residual_corrected_image,
        name=f"Residual corrected",
        colormap="gray"
    )
    show_info(f"Created new layer: {new_layer_1.name}, {new_layer_2.name}")
    print(f"Created new layer: {new_layer_1.name}, {new_layer_2.name}")
    return


# ============================================================================
# GUI widgets container
# ============================================================================
def full_plugin_widget():
    w1 = widget_1()
    w2 = widget_2()
    w3 = widget_3()
    w4 = widget_4()

    # Auto-chain each widget's output into the next widget's input
    @w1.called.connect
    def _chain_af_score(af_score_layer):
        w2.image_layer.value = af_score_layer

    @w2.called.connect
    def _chain_af_mask(af_mask_layer):
        w3.af_mask.value = af_mask_layer

    @w3.called.connect
    def _chain_primary_correction(result):
        af_object_mask_layer, primary_corrected_layer = result
        w4.af_object_mask.value = af_object_mask_layer
        w4.primary_corrected_image.value = primary_corrected_layer

    full_plugin = ScrollableContainer(
        widgets=[w1, Label(value=" "), w2, Label(value=" "), w3, Label(value=" "), w4],
        labels=False,
        layout="vertical",
    )
    return full_plugin