"""Optional Depth Anything V2 Small estimator. Copied from rei-test/toolkits/faceted-creature-kit/facet_depth.py
(model_estimator, unchanged). Needs onnxruntime and the model file (default ~/rei-briefs/models/
depth-anything-v2-small/model.onnx). Used only by `trace_step.py --depth MODEL`; nothing else needs it."""
from pathlib import Path

import cv2
import numpy as np

MEAN, SPREAD = (.485, .456, .406), (.229, .224, .225)
PATCH = 14                   # the model works in squares of this many pixels


def model_estimator(path: Path, detail: int):
    if not Path(path).is_file():
        raise FileNotFoundError(f'no depth model at {path}')
    import onnxruntime
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = 2
    session = onnxruntime.InferenceSession(str(path), options, providers=['CPUExecutionProvider'])

    def estimate(picture: np.ndarray) -> np.ndarray:
        height, width = picture.shape[:2]
        scale = detail / min(height, width)
        size = [max(PATCH, round(v * scale / PATCH) * PATCH) for v in (width, height)]
        small = cv2.resize(picture, tuple(size), interpolation=cv2.INTER_CUBIC)[..., ::-1] / 255.0
        feed = ((small - MEAN) / SPREAD).transpose(2, 0, 1)[None].astype(np.float32)
        found = session.run(None, {'pixel_values': feed})[0][0]
        return cv2.resize(found, (width, height), interpolation=cv2.INTER_LINEAR)

    return estimate
