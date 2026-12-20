import numpy as np
import scipy
import skimage

__all__ = [
    "calculate_af_score",
    "create_af_mask",
    "label_objects",
    "apply_primary_af_correction",
    "apply_residual_af_correction",
]


def calculate_af_score(
    image: np.ndarray,
    af_reference_channels: list[int],
    ord: float = 1,
) -> np.ndarray:
    norm = np.linalg.norm(image[af_reference_channels], ord=ord, axis=0)
    af_score = norm / len(af_reference_channels) ** (1 / ord) / 255
    af_score = np.clip(af_score, 0, 1) # Float truncation error prevention
    return af_score

def create_af_mask(
    af_score: np.ndarray,
    score_threshold: float,
) -> np.ndarray:
    af_mask = af_score > score_threshold
    af_mask = af_mask.astype(bool)
    return af_mask

def label_objects(
    image: np.ndarray,
) -> np.ndarray:
    thresholds = [
        skimage.filters.threshold_otsu(image[channel])
        for channel in range(image.shape[0])
    ]

    labeled_object_masks = [
        skimage.measure.label(image[channel] > thresholds[channel])
        for channel in range(image.shape[0])
    ]
    labeled_object_masks = np.array(labeled_object_masks)
    return labeled_object_masks

def apply_primary_af_correction(
    image: np.ndarray,
    af_mask: np.ndarray,
    af_overlap_threshold: float, # alpha
    min_object_area: int, # beta
    excluded_channels: list,
) -> tuple[np.ndarray, np.ndarray]:
    # Initializing
    labeled_object_masks = label_objects(image)
    af_object_mask = np.zeros(image.shape)
    af_mask = af_mask.astype('int32')

    # Process each channel
    for channel in range(len(labeled_object_masks)):
        channel_object_labels = labeled_object_masks[channel]

        # Get unique object labels for the current channel (ignore background=0)
        object_labels = np.unique(channel_object_labels)
        object_labels = object_labels[object_labels > 0]

        if object_labels.size == 0:
            continue

        # Calculate area for all objects at once
        area_by_label = np.bincount(channel_object_labels.ravel())
        object_areas = area_by_label[object_labels]

        # Calculate AF overlap for all objects at once using the single af_mask
        af_overlap_counts = scipy.ndimage.sum_labels(af_mask, channel_object_labels, index=object_labels)

        # Apply conditions to all objects at once (vectorized)
        undersized_object_mask = (af_overlap_counts > 0) & (object_areas < min_object_area)
        high_af_overlap_mask = af_overlap_counts > (af_overlap_threshold * object_areas)

        # Combine conditions and find the labels of objects to remove
        af_labels_mask = undersized_object_mask | high_af_overlap_mask
        af_labels = object_labels[af_labels_mask]

        # Generate the final mask for the channel if any objects are flagged
        if af_labels.size > 0:
            channel_flagged_mask = np.isin(channel_object_labels, af_labels)
            af_object_mask[channel] = channel_flagged_mask

    af_object_mask = af_object_mask.astype('bool')
    # Excluded channels are never corrected
    if len(excluded_channels) > 0:
        af_object_mask[excluded_channels] = 0
    primary_corrected_image = image * (~af_object_mask)

    return af_object_mask, primary_corrected_image

def apply_residual_af_correction(
    image: np.ndarray,
    af_object_mask: np.ndarray,
    primary_corrected_image: np.ndarray,
    max_residual_distance: int = 5,
) -> tuple[np.ndarray, np.ndarray]:
    # Region within max_residual_distance of a removed object, excluding the object itself
    residual_search_region = scipy.ndimage.binary_dilation(
        af_object_mask, iterations=max_residual_distance, axes=(1, 2)
    )
    residual_search_region = residual_search_region & (~af_object_mask)

    # One-pixel-wide boundary shell of each removed object, used to sample local AF level
    object_dilated = scipy.ndimage.binary_dilation(af_object_mask, iterations=1, axes=(1, 2))
    object_eroded = scipy.ndimage.binary_erosion(af_object_mask, iterations=1, axes=(1, 2))
    object_boundary_shell = object_dilated * (~object_eroded)

    estimated_residual_signal = scipy.ndimage.gaussian_filter(image * object_boundary_shell, sigma=1, axes=(1, 2))
    estimated_residual_signal = estimated_residual_signal * (residual_search_region)

    residual_corrected_image = (primary_corrected_image - estimated_residual_signal) * (primary_corrected_image > estimated_residual_signal)
    return estimated_residual_signal, residual_corrected_image