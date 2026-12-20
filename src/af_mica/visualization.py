import matplotlib
import matplotlib.pyplot as plt
import random
import numpy as np

__all__ = ["show_overlay"]


def show_overlay(
    image: np.ndarray,
    channels: list[int],
    colors: list[str] = None,
    save: bool = False,
    fname: str = None,
    dpi: float = None,
) -> None:
    fig, ax = plt.subplots()

    # Random color generation
    if not colors:
        colors = random.sample(list(matplotlib.colors.CSS4_COLORS.keys()), len(channels))
    cmaps = [matplotlib.colors.LinearSegmentedColormap.from_list("", ("k", c)) for c in colors]

    # Multi-channel plotting
    plot_img = [cmap(image[idx]) for idx, cmap in zip(channels, cmaps)]
    plot_img = np.array(plot_img).sum(axis=0)
    ax.matshow(plot_img)
    ax.set_xticks([])
    ax.set_yticks([])

    dpi = dpi if dpi else 'figure'
    if save:
        plt.savefig(fname, dpi=dpi)
    else:
        plt.show()
    return
