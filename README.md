# AF-MICA

**AF-MICA**: Autofluorescence correction through Morphology and Intensity norm-based Corrective Assessment

AF-MICA corrects autofluorescence (AF) artifacts in multiplexed microscopy images. Autofluorescence is a common problem in multiplexed image analysis, where broad-spectrum background signal can be mistaken for genuine marker signal. AF-MICA scores, masks, and removes AF signal channel-by-channel while trying to preserve real object signal, and ships both as a plain Python library and as a napari GUI plugin.

## Installation

AF-MICA supports both a console-only environment and a napari plugin. From this directory (the one containing `src/` and `pyproject.toml`):

```bash
# Console-only usage
pip install .

# Also install napari plugin dependencies (napari, magicgui, magic-class, pyqt6)
pip install ".[gui]"
```

Requires Python >= 3.9.

## How to use

### 1. Console / script usage

```python
import af_mica
```

The full pipeline runs through five functions exported from `af_mica`:

| Step | Function | Purpose |
|---|---|---|
| 1 | `calculate_af_score` | Compute a per-pixel AF score from a set of AF-reference channels |
| 2 | `create_af_mask` | Threshold the AF score into a boolean AF mask |
| 3 | `label_objects` | Label connected objects in each channel (Otsu-thresholded) |
| 4 | `apply_primary_af_correction` | Remove objects that overlap the AF mask or are too small |
| 5 | `apply_residual_af_correction` | Estimate and subtract residual AF signal bleeding around removed objects |

`label_objects` is called internally by `apply_primary_af_correction`, so you generally don't need to call it yourself unless you want the labeled masks directly.

Images are expected as `numpy.ndarray` with shape `[C, X, Y]` (channel-first).

#### Quick example

```python
import af_mica
import tifffile  # to load .tif images

# Raw multiplexed image, channel-first: [C, X, Y]
raw = tifffile.imread("tests/BTC_1.tif")

# 1. AF score: channels that define the AF reference signal
af_reference_channels = [1, 2, 5, 14, 15]
af_score = af_mica.calculate_af_score(raw, af_reference_channels)

# 2. AF mask: threshold the AF score (tau)
score_threshold = 0.25
af_mask = af_mica.create_af_mask(af_score, score_threshold)

# 3. Primary correction: remove objects overlapping the AF mask
af_overlap_threshold = 0.4   # alpha - overlap fraction that triggers removal
min_object_area = 8          # beta  - objects smaller than this are removed on any AF overlap
excluded_channels = [0]      # channels that are never corrected
correction_mask, primary_corrected = af_mica.apply_primary_af_correction(
    raw, af_mask, af_overlap_threshold, min_object_area, excluded_channels
)

# 4. Residual correction: estimate and subtract AF signal bleeding near removed objects
max_residual_distance = 7    # d_max
estimated_residual, residual_corrected = af_mica.apply_residual_af_correction(
    raw, correction_mask, primary_corrected, max_residual_distance
)

# Visualize a few channels of the corrected result
af_mica.show_overlay(residual_corrected, channels=[0, 1, 2, 3, 4])
```

A runnable version of this walkthrough, using the bundled `tests/BTC_1.tif` sample image, is in `tests/tests.ipynb`.

#### Key parameters

- `af_reference_channels` — channel indices used to compute the AF score (e.g. broad-spectrum / non-specific channels).
- `score_threshold` ($\tau$) — AF score cutoff above which a pixel counts toward the AF mask.
- `af_overlap_threshold` ($\alpha$) — fraction of an object's area that must overlap the AF mask for the object to be removed.
- `min_object_area` ($\beta$) — objects smaller than this are removed if they have *any* AF overlap, regardless of alpha.
- `excluded_channels` — channels skipped entirely by primary correction (e.g. nuclear/structural channels you never want corrected).
- `max_residual_distance` ($d_{max}$) — dilation radius (in pixels) used to search for and estimate residual AF signal around removed objects.

### 2. napari plugin usage

Install with the `gui` extra (`pip install ".[gui]"`), then launch napari from the same environment:

```bash
napari
```

AF-MICA appears under the napari **Plugins** menu as "AF MICA". The plugin exposes the same five-step pipeline as four chained widgets:

1. **Calc AF score** — input image + AF reference channel indices -> AF score layer
2. **Generate AF mask** — AF score + threshold (tau) -> AF mask layer
3. **Apply primary correction** — raw image + AF mask + alpha/beta/excluded channels -> correction mask + primary corrected image
4. **Residual correction** — raw image + correction mask + primary corrected image + d_max -> estimated residual + residual corrected image

Each widget's output is automatically wired into the next widget's input layer field, so you can run them in order without manually reselecting layers.

## Visualization

`af_mica.show_overlay(image, channels, colors=None, save=False, fname=None, dpi=None)` overlays a subset of channels from a `[C, X, Y]` image as a single false-color composite using matplotlib. If `colors` is omitted, random CSS4 colors are assigned per channel. Set `save=True` with `fname` to write the figure to disk instead of displaying it.

## License

This package is licensed under the **PolyForm Noncommercial License 1.0.0**:

- **Research/Academic Use:** Allowed (Free)
- **Commercial Use:** Prohibited (requires a separate agreement)
- **Attribution:** Required
- **Third-Party Licenses:** See the `LICENSES/` directory for bundled dependency licenses (napari, magicgui, magic-class, matplotlib, numpy, scikit-image, scipy).

See the [LICENSE](LICENSE) file for the full text and terms.

## Citation

We are currently preparing a journal submission. If you use AF-MICA in your research, please cite our article when it becomes available.

## Authors

- Kyemyung Park (kyemyung.park@unist.ac.kr)
- Injun Choi (injun6@unist.ac.kr)
