#!/usr/bin/env python3
"""Merge two shots of the same group: keep the base shot, and blend in chosen
faces from another shot (aligned on each face, with soft feathered edges).
Only real pixels from the photos are used; nothing is generated."""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "photos", "shot_6.jpg")
SRC = os.path.join(HERE, "photos", "shot_3.jpg")
OUT = os.path.join(HERE, "photos", "merged.jpg")

# Faces to take from SRC, as ellipses in BASE coordinates: (cx, cy, half-width, half-height)
FACES = {
    "middle boy": (637, 1062, 56, 70),
    "grandma": (955, 978, 50, 70),
}


def align(base, src, cx, cy, rx, ry):
    """Similarity transform mapping SRC onto BASE, from features on this face only."""
    sift = cv2.SIFT_create()
    gb, gs = cv2.cvtColor(base, cv2.COLOR_BGR2GRAY), cv2.cvtColor(src, cv2.COLOR_BGR2GRAY)
    mb = np.zeros(gb.shape, np.uint8)
    cv2.ellipse(mb, (cx, cy), (int(rx * 1.3), int(ry * 1.25)), 0, 0, 360, 255, -1)
    ms = np.zeros(gs.shape, np.uint8)
    cv2.rectangle(ms, (cx - 4 * rx, cy - 3 * ry), (cx + 4 * rx, cy + 3 * ry), 255, -1)
    kb, db = sift.detectAndCompute(gb, mb)
    ks, ds = sift.detectAndCompute(gs, ms)
    m = cv2.BFMatcher().knnMatch(ds, db, k=2)
    good = [a for a, b in m if a.distance < 0.75 * b.distance]
    ps = np.float32([ks[g.queryIdx].pt for g in good])
    pb = np.float32([kb[g.trainIdx].pt for g in good])
    M, inl = cv2.estimateAffinePartial2D(ps, pb, method=cv2.RANSAC, ransacReprojThreshold=3.0)
    return M, int(inl.sum()), len(good)


def main():
    base, src = cv2.imread(BASE), cv2.imread(SRC)
    out = base.astype(np.float32)
    for name, (cx, cy, rx, ry) in FACES.items():
        M, n_in, n = align(base, src, cx, cy, rx, ry)
        s = np.hypot(M[0, 0], M[1, 0]); ang = np.degrees(np.arctan2(M[1, 0], M[0, 0]))
        print(f"{name}: {n_in}/{n} matches agree, scale {s:.3f}, rotation {ang:.1f} deg")
        if n_in < 8:
            sys.exit(f"{name}: not enough matching detail to align safely")
        warped = cv2.warpAffine(src, M, (base.shape[1], base.shape[0]), flags=cv2.INTER_LANCZOS4)
        mask = np.zeros(base.shape[:2], np.float32)
        cv2.ellipse(mask, (cx, cy), (rx, ry), 0, 0, 360, 1.0, -1)
        mask = cv2.GaussianBlur(mask, (0, 0), 9)[..., None]
        # match overall brightness/colour of the face to the base shot
        w = mask[..., 0] > 0.5
        gain = base[w].astype(np.float32).mean(0) / np.maximum(warped[w].astype(np.float32).mean(0), 1)
        out = out * (1 - mask) + np.clip(warped * gain, 0, 255) * mask
    cv2.imwrite(OUT, np.clip(out, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 97])
    print("wrote", OUT)


if __name__ == "__main__":
    main()
