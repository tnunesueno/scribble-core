"""Measure the exported integer CNN on real Quick, Draw! validation drawings.

Uses the notebook's 64 validation drawings per class (rows 1024-1087), so the
result compares directly with the accuracy printed during training.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import io
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

import numpy as np

from host import BUILD, reference

URL = "https://storage.googleapis.com/quickdraw_dataset/full/numpy_bitmap/"
FIRST, COUNT = 1024, 64


def read_range(url, start, size):
    request = Request(url, headers={"Range": f"bytes={start}-{start+size-1}"})
    with urlopen(request, timeout=60) as stream:
        if stream.status != 206:
            raise OSError(f"Server ignored the byte range for {url}")
        return stream.read(size)


def fetch(name):
    """Download only the validation rows of one category."""
    url = URL + quote(str(name)) + ".npy"
    header = io.BytesIO(read_range(url, 0, 512))
    if np.lib.format.read_magic(header) != (1, 0):
        raise ValueError(f"Unexpected file format for {name}")
    shape, fortran, dtype = np.lib.format.read_array_header_1_0(header)
    if shape[0] < FIRST+COUNT or shape[1:] != (784,) or fortran or dtype != np.uint8:
        raise ValueError(f"Unexpected data for {name}")
    data = read_range(url, header.tell() + FIRST*784, COUNT*784)
    return np.frombuffer(data, np.uint8).reshape(COUNT, 784)


def load_drawings(names):
    cache = BUILD / "validation.npz"
    if cache.exists():
        with np.load(cache, allow_pickle=False) as data:
            if np.array_equal(data["names"], names):
                return data["images"]
    print("Downloading about 17 MB of drawings")
    with ThreadPoolExecutor(16) as pool:
        images = np.stack(list(pool.map(fetch, names)))
    BUILD.mkdir(exist_ok=True)
    np.savez(cache, images=images, names=names)
    return images


def scores(model, pixels):
    """host.reference for many drawings at once. Float64 sums are exact here."""
    count = len(pixels)
    x = pixels.astype(np.float64).reshape(count, 1, 28, 28)
    for i in range(5):
        w = model[f"w{i}"]
        w = w.reshape(len(w), -1).astype(np.float64)
        if i < 3:
            side = x.shape[2]
            padded = np.pad(x, ((0, 0), (0, 0), (1, 1), (1, 1)))
            patches = np.lib.stride_tricks.sliding_window_view(padded, (3, 3), axis=(2, 3))
            patches = patches.transpose(0, 2, 3, 1, 4, 5).reshape(-1, w.shape[1])
            x = (patches @ w.T + model[f"b{i}"]).reshape(count, side, side, -1)
            x = x.transpose(0, 3, 1, 2)
        else:
            x = x.reshape(count, -1) @ w.T + model[f"b{i}"]
        if i == 4:
            return x.astype(np.int64)
        shift = int(model[f"s{i}"])
        x = np.floor((x + (1 << shift)//2) / (1 << shift)).clip(0, 127)
        if i < 3:
            size = side // 2
            x = x[:, :, :2*size, :2*size].reshape(count, -1, size, 2, size, 2).max((3, 5))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=Path("model.npz"))
    args = parser.parse_args()
    with np.load(args.model, allow_pickle=False) as data:
        model = dict(data)
    names = model["names"]
    # The chip takes 0-127, the drawings are 0-255.
    pixels = np.rint(load_drawings(names) * (127/255)).astype(np.int8)

    hits = np.empty((len(names), COUNT, 3), bool)
    for label in range(len(names)):
        result = scores(model, pixels[label])
        if label % 10 == 0 and not np.array_equal(result[0], reference(model, pixels[label, 0])):
            raise SystemExit(f"Batch scores differ from host.py for {names[label]}")
        hits[label] = np.argsort(-result, axis=1, kind="stable")[:, :3] == label

    print(f"{len(names)*COUNT:,} drawings, integer model")
    print(f"Top 1 {hits[..., 0].mean():.2%} | Top 3 {hits.any(2).mean():.2%}")
    by_class = hits.any(2).mean(1)
    order = np.argsort(by_class, kind="stable")
    for title, ids in (("Hardest", order[:8]), ("Easiest", order[:-9:-1])):
        print(f"{title} (top 3):", ", ".join(f"{names[i]} {by_class[i]:.0%}" for i in ids))
