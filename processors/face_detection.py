import numpy as np
import cv2


class FaceDetector:
    def __init__(self, proto_path: str, weights_paths: str, threshold: float=0.5):
        self.face_net = cv2.dnn.readNetFromCaffe(proto_path, weights_paths)
        self.threshold = threshold   

    def __call__(self, img:np.ndarray) -> np.ndarray:
        result = img.copy()
        (h, w) = img.shape[:2]
        blob = cv2.dnn.blobFromImage(
            cv2.resize(img, (300, 300)), 1.0, (300, 300), (104.0, 177.0, 123.0)
        )
        self.face_net.setInput(blob)
        detections = self.face_net.forward()

        for i in range(detections.shape[2]):
            confidence = detections[0, 0, i, 2]
            if confidence > 0.5:
                box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                (startX, startY, endX, endY) = box.astype("int")
                cv2.rectangle(result, (startX, startY), (endX, endY), (0, 255, 0), 2)
                
        return result       