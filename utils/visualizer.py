class Visualizer:
    @staticmethod
    def draw_bounding_boxes(image, boxes, roi_names=None, colors=None):
        """
        Draw bounding boxes on an image

        Parameters:
        -----------
        image : numpy.ndarray
            The image to draw on
        boxes : list
            List of bounding boxes in format (x1, y1, x2, y2)
        roi_names : list, optional
            List of names for each ROI
        colors : list, optional
            List of colors for each ROI

        Returns:
        --------
        numpy.ndarray
            Image with bounding boxes drawn
        """
        import cv2
        import numpy as np

        # Make a copy to avoid modifying the original
        img_copy = image.copy()

        # Ensure roi_names is a list or None
        if roi_names is not None and not isinstance(roi_names, (list, tuple)):
            roi_names = [roi_names]

        # Default colors if none provided
        if colors is None:
            colors = [(0, 255, 0)]  # Default to green

        # Ensure colors is a list
        if not isinstance(colors, (list, tuple)):
            colors = [colors]

        # Draw each box
        for i, box in enumerate(boxes):
            # Skip if box is None
            if box is None:
                continue

            # Ensure box is a tuple/list with 4 elements
            if not isinstance(box, (tuple, list)) or len(box) != 4:
                print(f"Warning: Invalid box format: {box}")
                continue

            # Extract coordinates
            x1, y1, x2, y2 = box

            # Get color for this box
            color = colors[i % len(colors)]

            # Draw rectangle
            cv2.rectangle(img_copy, (x1, y1), (x2, y2), color, 2)

            # Draw name if provided
            if roi_names is not None and i < len(roi_names):
                name = roi_names[i]
                # Skip if name is None
                if name is None:
                    continue

                # Force name to be a string
                name = str(name)

                # Draw text
                cv2.putText(
                    img_copy, name,
                    (x1, y1 - 10 if y1 > 20 else y1 + 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2
                )

        return img_copy