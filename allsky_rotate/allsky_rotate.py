import cv2
import math
import json
import os
import time
import fcntl
import tempfile
import numpy as np
from pathlib import Path
import allsky_shared
from allsky_base import ALLSKYMODULEBASE


class ALLSKYROTATE(ALLSKYMODULEBASE):

    meta_data = {
        "name": "Rotate Image",
        "description": "Interactive image rotation, circular mask, compass overlay, dynamic camera resolution, selectable interpolation and performance statistics.",
        "module": "allsky_rotate",
        "docs": "docs/allsky_modules/extra/rotate_image.html",
        "version": "v1.0.0-dev.3",
        "centersettings": "false",
        "testable": "false",
        "group": "Image Adjustments",
        "events": [
            "day",
            "night"
        ],
        "extradata": {
            "values": {
                "AS_ROTATEANGLE": {
                    "name": "${ROTATEANGLE}",
                    "format": "",
                    "sample": "",
                    "group": "Rotate Image",
                    "description": "Applied rotation angle in degrees (-180 to less than 180). Positive values indicate counterclockwise rotation.",
                    "type": "number"
                },
                "AS_ROTATECX": {
                    "name": "${ROTATECX}",
                    "format": "",
                    "sample": "",
                    "group": "Rotate Image",
                    "description": "Rotation center X coordinate in full-resolution pixels.",
                    "type": "number"
                },
                "AS_ROTATECY": {
                    "name": "${ROTATECY}",
                    "format": "",
                    "sample": "",
                    "group": "Rotate Image",
                    "description": "Rotation center Y coordinate in full-resolution pixels.",
                    "type": "number"
                },
                "AS_ROTATETX": {
                    "name": "${ROTATETX}",
                    "format": "",
                    "sample": "",
                    "group": "Rotate Image",
                    "description": "Horizontal translation after rotation in full-resolution pixels. Positive values move the image right.",
                    "type": "number"
                },
                "AS_ROTATETY": {
                    "name": "${ROTATETY}",
                    "format": "",
                    "sample": "",
                    "group": "Rotate Image",
                    "description": "Vertical translation after rotation in full-resolution pixels. Positive values move the image down.",
                    "type": "number"
                }
            }
        },
        "arguments": {
            "angle": "0",
            "rotation_mode": "manual",
            "center_calibrated": "1",
            "mask_enabled": "0",
            "mask_diameter": "3300",
            "mask_offset_x": "0",
            "mask_offset_y": "0",
            "swap_ew": "0",
            "compass_enabled": "0",
            "compass_size": "105",
            "compass_color": "#FF3333",
            "compass_offset": "24",
            "compass_language": "de",
            "resolution_mode": "auto",
            "camera_preset": "asi676",
            "custom_width": "3552",
            "custom_height": "3552",
            "interpolation": "lanczos"
        },
        "argumentdetails": {
            "preview": {
                "tab": "Live Preview",
                "type": {
                    "fieldtype": "html"
                },
                "source": "file",
                "file": "rotation_preview.html"
            },
            "rotation_mode": {
                "required": "true",
                "description": "Rotation Mode",
                "help": "manual = image center, calibrated = fisheye optical center."
            },
            "center_calibrated": {
                "required": "true",
                "description": "Center Calibrated Result",
                "help": "Align the calibrated optical center with the geometric image center."
            },
            "angle": {
                "required": "true",
                "description": "Rotation Angle",
                "help": "Degrees. Positive = counterclockwise. Negative = clockwise."
            },
            "mask_enabled": {
                "required": "true",
                "description": "Enable Circular Mask",
                "help": "0 = disabled, 1 = enabled."
            },
            "mask_diameter": {
                "required": "true",
                "description": "Image Circle Diameter",
                "help": "Diameter of the circular mask in full-resolution pixels."
            },
            "mask_offset_x": {
                "required": "true",
                "description": "Mask Center Offset X",
                "help": "Horizontal offset in pixels. Positive = right."
            },
            "mask_offset_y": {
                "required": "true",
                "description": "Mask Center Offset Y",
                "help": "Vertical offset in pixels. Positive = down."
            },
            "swap_ew": {
                "required": "true",
                "description": "Swap East / West",
                "help": "0 = normal, 1 = swapped. Applies to preview and compass overlay."
            },
            "compass_enabled": {
                "required": "true",
                "description": "Enable Compass Overlay",
                "help": "0 = disabled, 1 = enabled."
            },
            "compass_size": {
                "required": "true",
                "description": "Compass Font Size",
                "help": "Approximate character height in pixels."
            },
            "compass_color": {
                "required": "true",
                "description": "Compass Font Color",
                "help": "Hex RGB color, for example #FF3333."
            },
            "compass_offset": {
                "required": "true",
                "description": "Compass Edge Distance",
                "help": "Distance from the image edge in pixels."
            },
            "compass_language": {
                "required": "true",
                "description": "Compass Language",
                "help": "de = German (O), en = English (E)."
            },
            "camera_settings": {
                "tab": "Camera Settings",
                "type": {
                    "fieldtype": "html"
                },
                "source": "file",
                "file": "camera_settings.html"
            },
            "image_processing": {
                "tab": "Image Processing",
                "type": {
                    "fieldtype": "html"
                },
                "source": "file",
                "file": "image_processing.html"
            },
            "flow_settings": {
                "tab": "Flow Settings",
                "type": {
                    "fieldtype": "html"
                },
                "source": "file",
                "file": "flow_settings.html"
            },
            "resolution_mode": {
                "required": "true",
                "description": "Resolution Mode",
                "help": "Configured in the Camera Settings tab."
            },
            "camera_preset": {
                "required": "true",
                "description": "Camera Preset",
                "help": "Configured in the Camera Settings tab."
            },
            "custom_width": {
                "required": "true",
                "description": "Custom Image Width",
                "help": "Configured in the Camera Settings tab."
            },
            "custom_height": {
                "required": "true",
                "description": "Custom Image Height",
                "help": "Configured in the Camera Settings tab."
            },
            "interpolation": {
                "required": "true",
                "description": "Interpolation Method",
                "help": "Configured in the Image Processing tab."
            }
        },
        "changelog": {
            "v1.0.0-dev.3": [
                {
                    "author": "ThomasFruth-png",
                    "changes": "Added native Extra Data publication for the latest successful rotation and translation."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Reduced storage writes through change detection and a 300-second refresh interval."
                }
            ],
            "v1.0.0-dev.2": [
                {
                    "author": "ThomasFruth-png",
                    "changes": "Clarified the two-step saving process in the WebUI, README and module documentation using the native Allsky button labels."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Added native Variables tab support without additional persistent data writes."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Added optional calibrated image centering using a single affine transformation."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Published horizontal and vertical translation variables for downstream coordinate transformations."
                }
            ],
            "v1.0.0-dev.1": [
                {
                    "author": "ThomasFruth-png",
                    "changes": "Initial development release for AllskyTeam."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Interactive live preview with manual image rotation."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Optional calibrated rotation around the optical center."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Automatic fallback to manual rotation when calibration is unavailable or invalid."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Automatic camera resolution detection, camera presets and custom resolutions."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Support for square and rectangular image formats."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Adjustable circular mask with independent horizontal and vertical offsets."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Customizable compass overlay with English and German direction labels."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Support for 8-bit and 16-bit monochrome and color images."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Anti-aliased compass rendering for 16-bit images."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Selectable nearest-neighbor, linear, cubic and Lanczos interpolation."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Independent RAM-based daytime and nighttime performance statistics."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Import settings from the opposite enabled flow."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Native Allsky light and dark theme support."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Integrated Allsky documentation."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Rotation angle and center published for downstream modules."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Safe cleanup of generated files."
                },
                {
                    "author": "ThomasFruth-png",
                    "changes": "Automated regression suite with 84 passing test groups."
                }
            ]
        }
    }


    def update_image_geometry(
        self, image, calibration=None, calibration_reason=None
    ):
        try:
            height, width = image.shape[:2]

            target = Path(allsky_shared.ALLSKY_WEBUI) / "allsky" / "rotation_geometry.json"

            geometry = {
                "width": int(width),
                "height": int(height),
                "channels": (
                    1 if image.ndim == 2
                    else int(image.shape[2])
                ),
                "bit_depth": int(image.dtype.itemsize * 8),
                "dtype": str(image.dtype),
                "calibration": {
                    "available": calibration is not None,
                    "rot_deg": (
                        calibration["angle"]
                        if calibration is not None else None
                    ),
                    "cx": (
                        calibration["cx"]
                        if calibration is not None else None
                    ),
                    "cy": (
                        calibration["cy"]
                        if calibration is not None else None
                    ),
                    "flip": (
                        calibration["flip"]
                        if calibration is not None else None
                    ),
                    "width": (
                        int(width)
                        if calibration is not None else None
                    ),
                    "height": (
                        int(height)
                        if calibration is not None else None
                    ),
                    "reason": calibration_reason
                }
            }

            if target.exists():
                try:
                    previous = json.loads(target.read_text())
                    if previous == geometry:
                        return
                except (ValueError, OSError):
                    pass

            temp = target.with_name(
                f"rotation_geometry_{os.getpid()}.tmp"
            )

            temp.write_text(
                json.dumps(geometry, indent=4),
                encoding="utf-8"
            )

            temp.chmod(0o644)
            os.replace(temp, target)

        except Exception as e:
            self.log(0, f"Geometry warning: {e}")

    def update_preview(self, image):
        try:
            target = Path(allsky_shared.ALLSKY_WEBUI) / "allsky" / "rotation_preview.jpg"

            if target.exists():
                if time.time() - target.stat().st_mtime < 60:
                    return

            height, width = image.shape[:2]
            scale = min(1.0, 800.0 / max(width, height))

            preview = cv2.resize(
                image,
                (max(1, round(width * scale)),
                 max(1, round(height * scale))),
                interpolation=cv2.INTER_AREA
            )

            if preview.dtype == np.uint16:
                preview = (preview / 257).astype(np.uint8)

            temp = target.with_name(
                f"rotation_preview_{os.getpid()}.tmp.jpg"
            )

            if cv2.imwrite(
                str(temp),
                preview,
                [cv2.IMWRITE_JPEG_QUALITY, 90]
            ):
                os.replace(temp, target)

        except Exception as e:
            self.log(0, f"Preview warning: {e}")

    def apply_circular_mask(self, image):

        height, width = image.shape[:2]

        diameter = self.get_param(
            "mask_diameter", 3300, int
        )

        offset_x = self.get_param(
            "mask_offset_x", 0, int
        )

        offset_y = self.get_param(
            "mask_offset_y", 0, int
        )

        max_diameter = math.ceil(math.hypot(width, height))
        diameter = max(1, min(diameter, max_diameter))

        center_x = (width - 1) / 2.0 + offset_x
        center_y = (height - 1) / 2.0 + offset_y

        radius = diameter / 2.0

        # Single-channel mask, independent of image bit depth.
        mask = np.full(
            (height, width), 255, dtype=np.uint8
        )

        # Fixed-point coordinates preserve half-pixel centers.
        cv2.circle(
            mask,
            (round(center_x * 2), round(center_y * 2)),
            round(radius * 2),
            0,
            thickness=-1,
            lineType=cv2.LINE_8,
            shift=1
        )

        # Blacken only pixels outside the circular mask.

        image[mask != 0] = 0

        return image


    def apply_compass_overlay(self, image):

        height, width = image.shape[:2]

        size = self.get_param(
            "compass_size", 105, int
        )

        offset = self.get_param(
            "compass_offset", 24, int
        )

        color_hex = self.get_param(
            "compass_color", "#FF3333", str
        )

        language = self.get_param(
            "compass_language", "de", str
        )

        swap = self.get_param(
            "swap_ew", 0, int
        ) == 1

        short_side = min(width, height)

        min_size = max(1, round(30 * short_side / 3552))
        max_size = max(min_size, round(200 * short_side / 3552))
        max_offset = max(0, round(150 * short_side / 3552))

        size = max(min_size, min(size, max_size))
        offset = max(0, min(offset, max_offset))

        # Convert RGB hex color to OpenCV BGR.
        try:
            value = color_hex.strip().lstrip("#")

            if len(value) != 6:
                raise ValueError("Invalid color")

            red = int(value[0:2], 16)
            green = int(value[2:4], 16)
            blue = int(value[4:6], 16)

        except (ValueError, AttributeError):
            red, green, blue = 255, 51, 51

        # Support both 8-bit and 16-bit images.
        factor = 257 if image.dtype == np.uint16 else 1

        if image.ndim == 2 or image.shape[2] == 1:
            color = int(
                (0.299 * red +
                 0.587 * green +
                 0.114 * blue) * factor
            )
        else:
            color = (
                blue * factor,
                green * factor,
                red * factor
            )

        font = cv2.FONT_HERSHEY_SIMPLEX

        thickness = max(1, round(size / 18))

        font_scale = cv2.getFontScaleFromHeight(
            font, size, thickness
        )

        east = "O" if language.lower() == "de" else "E"

        west_label = east if swap else "W"
        east_label = "W" if swap else east

        def draw(label, position):

            (tw, th), baseline = cv2.getTextSize(
                label,
                font,
                font_scale,
                thickness
            )

            if position == "north":
                x = (width - tw) // 2
                y = offset + th

            elif position == "south":
                x = (width - tw) // 2
                y = height - offset - baseline

            elif position == "west":
                x = offset
                y = (height + th) // 2

            else:
                x = width - offset - tw
                y = (height + th) // 2

            if image.dtype == np.uint8:

                cv2.putText(
                    image,
                    label,
                    (int(x), int(y)),
                    font,
                    font_scale,
                    color,
                    thickness,
                    cv2.LINE_AA
                )

            elif image.dtype == np.uint16:

                # OpenCV antialiased text requires an 8-bit image.
                # Render a local alpha mask and blend into 16-bit data.

                padding = thickness + 3

                x0 = max(0, int(x) - padding)
                y0 = max(0, int(y) - th - padding)

                x1 = min(width, int(x) + tw + padding)
                y1 = min(height, int(y) + baseline + padding)

                if x1 <= x0 or y1 <= y0:
                    return

                alpha_mask = np.zeros(
                    (y1 - y0, x1 - x0),
                    dtype=np.uint8
                )

                cv2.putText(
                    alpha_mask,
                    label,
                    (int(x) - x0, int(y) - y0),
                    font,
                    font_scale,
                    255,
                    thickness,
                    cv2.LINE_AA
                )

                alpha = (
                    alpha_mask.astype(np.float32) / 255.0
                )

                roi = image[y0:y1, x0:x1]

                if roi.ndim == 3:
                    alpha = alpha[..., None]

                foreground = np.asarray(
                    color, dtype=np.float32
                )

                blended = (
                    roi.astype(np.float32) * (1.0 - alpha)
                    + foreground * alpha
                )

                roi[:] = np.clip(
                    np.rint(blended), 0, 65535
                ).astype(np.uint16)

            else:

                cv2.putText(
                    image,
                    label,
                    (int(x), int(y)),
                    font,
                    font_scale,
                    color,
                    thickness,
                    cv2.LINE_8
                )

        draw("N", "north")
        draw("S", "south")
        draw(west_label, "west")
        draw(east_label, "east")

        return image

    def record_performance(self, sample):

        try:
            args = getattr(allsky_shared, "args", None)

            flow = str(
                getattr(args, "tod", "")
            ).strip().lower()

            flow = {
                "daytime": "day",
                "nighttime": "night"
            }.get(flow, flow)

            if flow not in ("day", "night"):
                return

            test = str(
                self.get_param("ALLSKYTESTMODE", "false", str)
            ).lower()

            if test in ("true", "1", "yes"):
                return

            ram = Path("/dev/shm") / (
                f"allsky-rotate-{os.getuid()}"
            )

            ram.mkdir(mode=0o700, exist_ok=True)

            if ram.is_symlink():
                return

            if ram.stat().st_uid != os.getuid():
                return

            state = ram / f"{flow}.json"
            lock = ram / f"{flow}.lock"

            public_ram = Path("/dev/shm/allsky-rotate-public")

            public_ram.mkdir(mode=0o755, exist_ok=True)

            if public_ram.is_symlink():
                raise RuntimeError("Invalid public RAM directory")

            if public_ram.stat().st_uid != os.getuid():
                raise RuntimeError("Invalid public RAM ownership")

            public_ram.chmod(0o755)

            filename = f"rotation_performance_{flow}.json"

            target = public_ram / filename

            web_link = (
                Path(allsky_shared.ALLSKY_WEBUI) / "allsky" / filename
            )

            def save_json(path, value, mode):

                fd, name = tempfile.mkstemp(
                    dir=path.parent
                )

                temp = Path(name)

                try:
                    with os.fdopen(fd, "w") as f:
                        json.dump(
                            value,
                            f,
                            separators=(",", ":")
                        )

                    temp.chmod(mode)
                    os.replace(temp, path)

                finally:
                    if temp.exists():
                        temp.unlink()

            with lock.open("a") as guard:

                try:
                    fcntl.flock(
                        guard,
                        fcntl.LOCK_EX | fcntl.LOCK_NB
                    )
                except BlockingIOError:
                    return

                try:
                    stored = json.loads(state.read_text())
                except (OSError, ValueError):
                    stored = {}

                history = stored.get("history", [])

                if history:
                    if (
                        history[-1].get("signature")
                        != sample["signature"]
                    ):
                        history = []

                history = (history + [sample])[-30:]

                now = time.monotonic()

                last_export = stored.get(
                    "last_export", -60
                )

                if history:

                    summary = {}

                    for key in (
                        "total_ms",
                        "rotation_ms",
                        "mask_ms",
                        "compass_ms",
                        "preview_ms",
                        "geometry_ms",
                        "overhead_ms"
                    ):

                        values = [
                            row[key] for row in history
                        ]

                        summary[key] = {
                            "last": round(values[-1], 2),
                            "average": round(
                                sum(values) / len(values), 2
                            ),
                            "min": round(min(values), 2),
                            "max": round(max(values), 2)
                        }

                    payload = {
                        "version": "v1.0.0-dev.3",
                        "flow": flow,
                        "updated": time.time(),
                        "samples": len(history),
                        "latest": sample,
                        "statistics": summary
                    }

                    save_json(target, payload, 0o644)

                    if (
                        not web_link.is_symlink()
                        or os.readlink(web_link) != str(target)
                    ):
                        temp_link = web_link.with_name(
                            f".{filename}.{os.getpid()}.tmp"
                        )

                        try:
                            temp_link.unlink(missing_ok=True)
                            temp_link.symlink_to(target)
                            os.replace(temp_link, web_link)
                        finally:
                            temp_link.unlink(missing_ok=True)

                    last_export = now

                save_json(
                    state,
                    {
                        "history": history,
                        "last_export": last_export
                    },
                    0o600
                )

        except Exception as e:
            self.log(0, f"Performance warning: {e}")


    def load_fisheye_calibration(self, width, height):
        """Read and validate the optional fisheye calibration."""

        try:
            myfiles = allsky_shared.get_environment_variable(
                "ALLSKY_MYFILES_DIR"
            )

            if not myfiles:
                return None, "Allsky myFiles path unavailable"

            path = Path(myfiles) / "modules" / "calibration.json"

            if not path.is_file():
                return None, "No fisheye calibration found"

            data = json.loads(
                path.read_text(encoding="utf-8")
            )

            if not isinstance(data, dict):
                return None, "Invalid calibration format"

            required = (
                "cx", "cy", "rot_deg",
                "flip", "W", "H"
            )

            for key in required:
                if key not in data:
                    return None, f"Missing calibration field: {key}"

                value = data[key]

                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                ):
                    return None, f"Invalid calibration field: {key}"

            if data["W"] != width or data["H"] != height:
                return None, (
                    f"Calibration resolution mismatch: "
                    f"{data['W']}x{data['H']} "
                    f"!= {width}x{height}"
                )

            cx = float(data["cx"])
            cy = float(data["cy"])

            if not (
                0 <= cx <= width - 1
                and 0 <= cy <= height - 1
            ):
                return None, "Optical center outside image"

            if data["flip"] not in (-1, 1):
                return None, "Invalid calibration orientation"

            return {
                "angle": float(data["rot_deg"]) % 360,
                "cx": cx,
                "cy": cy,
                "flip": int(data["flip"])
            }, None

        except Exception as e:
            return None, f"Invalid fisheye calibration: {e}"


    def rotation_extra_data_test_mode(self):
        return str(
            self.get_param("ALLSKYTESTMODE", "false", str)
        ).strip().lower() in ("true", "1", "yes")

    def clear_rotation_extra_data(self):
        """Remove the last published transformation."""
        if self.rotation_extra_data_test_mode():
            return

        try:
            allsky_shared.delete_extra_data("allsky_rotate.json")
        except Exception as e:
            self.log(0, f"Rotate Extra Data cleanup warning: {e}")

    def publish_rotation_extra_data(self, values):
        """Publish the latest successful transformation for Allsky."""
        if self.rotation_extra_data_test_mode():
            return

        try:
            directory = allsky_shared.get_extra_dir(True)

            if not directory:
                return

            path = Path(directory) / "allsky_rotate.json"

            expected = allsky_shared.format_extra_data_json(
                values,
                self.meta_data["extradata"],
                "allsky_rotate"
            )

            try:
                age = time.time() - path.stat().st_mtime

                if 0 <= age < 300:
                    previous = json.loads(
                        path.read_text(encoding="utf-8")
                    )

                    if previous == expected:
                        return

            except (OSError, ValueError):
                pass

            allsky_shared.saveExtraData(
                file_name="allsky_rotate.json",
                extra_data=values,
                source="allsky_rotate",
                structure=self.meta_data["extradata"]
            )

        except Exception as e:
            self.clear_rotation_extra_data()
            self.log(0, f"Rotate Extra Data publication warning: {e}")

    def run(self):

        try:
            for name in (
                "AS_ROTATEANGLE",
                "AS_ROTATECX",
                "AS_ROTATECY",
                "AS_ROTATETX",
                "AS_ROTATETY"
            ):
                os.environ.pop(name, None)

            started = time.perf_counter()

            angle = self.get_param(
                "angle", 0.0, float
            )

            if not math.isfinite(angle):
                self.clear_rotation_extra_data()
                return "Invalid rotation angle"

            angle = angle % 360

            interpolation = self.get_param(
                "interpolation", "lanczos", str
            ).strip().lower()

            methods = {
                "nearest": cv2.INTER_NEAREST,
                "linear": cv2.INTER_LINEAR,
                "cubic": cv2.INTER_CUBIC,
                "lanczos": cv2.INTER_LANCZOS4
            }

            if interpolation not in methods:
                interpolation = "lanczos"

            mask_enabled = self.get_param(
                "mask_enabled", 0, int
            ) == 1

            compass_enabled = self.get_param(
                "compass_enabled", 0, int
            ) == 1

            image = allsky_shared.image

            if image is None:
                self.clear_rotation_extra_data()
                return "No image available"

            height, width = image.shape[:2]

            image_center = (
                (width - 1) / 2.0,
                (height - 1) / 2.0
            )

            center = image_center

            rotation_mode = self.get_param(
                "rotation_mode", "manual", str
            ).strip().lower()

            effective_mode = "manual"
            calibration_warning = None

            calibration, calibration_reason = (
                self.load_fisheye_calibration(width, height)
            )

            if rotation_mode == "calibrated":

                calibration_warning = calibration_reason

                if calibration is not None:

                    angle = calibration["angle"]

                    center = (
                        calibration["cx"],
                        calibration["cy"]
                    )

                    effective_mode = "calibrated"

                else:

                    self.log(
                        1,
                        "Rotate Image: "
                        + calibration_warning
                        + "; using manual rotation"
                    )

            center_calibrated = self.get_param(
                "center_calibrated", 1, int
            ) == 1

            translation_x = 0.0
            translation_y = 0.0

            if center_calibrated and effective_mode == "calibrated":
                translation_x = image_center[0] - center[0]
                translation_y = image_center[1] - center[1]

            has_translation = (
                translation_x != 0.0 or translation_y != 0.0
            )

            centered_rotation = (
                center == image_center and not has_translation
            )

            rotation_ms = 0.0
            mask_ms = 0.0
            compass_ms = 0.0

            effective_method = "none"

            # Geometry timing.

            step = time.perf_counter()

            self.update_image_geometry(
                image,
                calibration,
                calibration_reason
            )

            geometry_ms = (
                time.perf_counter() - step
            ) * 1000

            # Preview timing.

            step = time.perf_counter()

            self.update_preview(image)

            preview_ms = (
                time.perf_counter() - step
            ) * 1000

            # Rotation timing.

            step = time.perf_counter()

            if angle == 0 and not has_translation:

                rotated = image

            elif angle == 180 and centered_rotation:

                effective_method = "exact"

                rotated = cv2.rotate(
                    image, cv2.ROTATE_180
                )

            elif angle == 90 and width == height and centered_rotation:

                effective_method = "exact"

                rotated = cv2.rotate(
                    image,
                    cv2.ROTATE_90_COUNTERCLOCKWISE
                )

            elif angle == 270 and width == height and centered_rotation:

                effective_method = "exact"

                rotated = cv2.rotate(
                    image,
                    cv2.ROTATE_90_CLOCKWISE
                )

            else:

                effective_method = interpolation

                matrix = cv2.getRotationMatrix2D(
                    center, angle, 1.0
                )

                matrix[0, 2] += translation_x
                matrix[1, 2] += translation_y

                rotated = cv2.warpAffine(
                    image,
                    matrix,
                    (width, height),
                    flags=methods[interpolation],
                    borderMode=cv2.BORDER_CONSTANT,
                    borderValue=0
                )

            if angle != 0 or has_translation:
                rotation_ms = (
                    time.perf_counter() - step
                ) * 1000

            # Circular mask timing.

            if mask_enabled:

                step = time.perf_counter()

                rotated = self.apply_circular_mask(
                    rotated
                )

                mask_ms = (
                    time.perf_counter() - step
                ) * 1000

            # Compass timing.

            if compass_enabled:

                step = time.perf_counter()

                rotated = self.apply_compass_overlay(
                    rotated
                )

                compass_ms = (
                    time.perf_counter() - step
                ) * 1000

            allsky_shared.image = rotated

            applied_angle = ((angle + 180) % 360) - 180

            rotation_variables = {
                "AS_ROTATEANGLE": applied_angle,
                "AS_ROTATECX": center[0],
                "AS_ROTATECY": center[1],
                "AS_ROTATETX": translation_x,
                "AS_ROTATETY": translation_y
            }

            for name, value in rotation_variables.items():
                success = allsky_shared.setEnvironmentVariable(
                    name, str(value)
                )

                if not success:
                    for key in rotation_variables:
                        os.environ.pop(key, None)

                    self.log(
                        0,
                        f"Rotation variable publication failed: {name}"
                    )
                    self.clear_rotation_extra_data()
                    break
            else:
                self.publish_rotation_extra_data(rotation_variables)

            total_ms = (
                time.perf_counter() - started
            ) * 1000

            overhead_ms = max(
                0.0,
                total_ms
                - rotation_ms
                - mask_ms
                - compass_ms
                - preview_ms
                - geometry_ms
            )

            signature = [
                width,
                height,
                str(image.dtype),
                list(image.shape),
                angle,
                effective_mode,
                center[0],
                center[1],
                translation_x,
                translation_y,
                interpolation,
                mask_enabled,
                compass_enabled
            ]

            if mask_enabled:
                signature.extend([
                    self.get_param(
                        "mask_diameter", 3300, int
                    ),
                    self.get_param(
                        "mask_offset_x", 0, int
                    ),
                    self.get_param(
                        "mask_offset_y", 0, int
                    )
                ])

            if compass_enabled:
                signature.extend([
                    self.get_param(
                        "compass_size", 105, int
                    ),
                    self.get_param(
                        "compass_offset", 24, int
                    ),
                    self.get_param(
                        "compass_color", "#FF3333", str
                    ),
                    self.get_param(
                        "compass_language", "de", str
                    ),
                    self.get_param(
                        "swap_ew", 0, int
                    )
                ])

            self.record_performance({
                "timestamp": time.time(),
                "width": width,
                "height": height,
                "dtype": str(image.dtype),
                "angle": angle,
                "rotation_mode": rotation_mode,
                "effective_rotation_mode": effective_mode,
                "rotation_center_x": center[0],
                "rotation_center_y": center[1],
                "center_calibrated": center_calibrated,
                "translation_x": translation_x,
                "translation_y": translation_y,
                "calibration_warning": calibration_warning,
                "interpolation": interpolation,
                "effective_method": effective_method,
                "mask_enabled": mask_enabled,
                "compass_enabled": compass_enabled,
                "total_ms": round(total_ms, 3),
                "rotation_ms": round(rotation_ms, 3),
                "mask_ms": round(mask_ms, 3),
                "compass_ms": round(compass_ms, 3),
                "preview_ms": round(preview_ms, 3),
                "geometry_ms": round(geometry_ms, 3),
                "overhead_ms": round(overhead_ms, 3),
                "signature": signature
            })

            display_angle = (
                (angle + 180) % 360
            ) - 180

            return (
                f"Rotation: {display_angle:.2f} degrees | "
                f"Mode: {effective_mode} | "
                f"Method: {effective_method} | "
                f"Mask: {'ON' if mask_enabled else 'OFF'} | "
                f"Compass: {'ON' if compass_enabled else 'OFF'} | "
                f"Processing: {total_ms:.1f} ms"
            )

        except Exception as e:

            for name in self.meta_data["extradata"]["values"]:
                os.environ.pop(name, None)

            self.clear_rotation_extra_data()

            result = f"Rotate Image failed: {e}"

            self.log(0, f"ERROR: {result}")

            return result


def rotate(params, event):
    module = ALLSKYROTATE(params, event)
    return module.run()


def rotate_cleanup():
    """Remove generated rotation data when no active flow uses it."""

    try:
        config_dir = Path(allsky_shared.ALLSKY_MODULES)

        # Fail safely if a flow cannot be inspected.
        for flow in ("day", "night"):
            config_path = config_dir / f"postprocessing_{flow}.json"

            if not config_path.is_file():
                allsky_shared.log(
                    4, f"Rotate cleanup skipped: {flow} config missing"
                )
                return

            config = json.loads(
                config_path.read_text(encoding="utf-8")
            )

            for entry in config.values():
                if not isinstance(entry, dict):
                    continue

                if entry.get("module") != "allsky_rotate.py":
                    continue

                enabled = entry.get("enabled", True)

                if str(enabled).lower() not in ("false", "0", "no"):
                    allsky_shared.log(
                        4, f"Rotate cleanup skipped: active in {flow}"
                    )
                    return

        try:
            allsky_shared.delete_extra_data("allsky_rotate.json")
        except Exception as e:
            allsky_shared.log(
                0, f"Rotate Extra Data cleanup warning: {e}"
            )

        web = Path(allsky_shared.ALLSKY_WEBUI) / "allsky"

        private_ram = Path("/dev/shm") / (
            f"allsky-rotate-{os.getuid()}"
        )

        public_ram = Path("/dev/shm/allsky-rotate-public")

        # Delete only explicitly known generated files.
        web_files = (
            "rotation_geometry.json",
            "rotation_preview.jpg",
            "rotation_performance_day.json",
            "rotation_performance_night.json"
        )

        for filename in web_files:
            (web / filename).unlink(missing_ok=True)

        ram_locations = (
            (
                private_ram,
                ("day.json", "night.json", "day.lock", "night.lock")
            ),
            (
                public_ram,
                (
                    "rotation_performance_day.json",
                    "rotation_performance_night.json"
                )
            )
        )

        for directory, filenames in ram_locations:

            if directory.is_symlink():
                continue

            if not directory.is_dir():
                continue

            if directory.stat().st_uid != os.getuid():
                continue

            for filename in filenames:
                (directory / filename).unlink(missing_ok=True)

            try:
                directory.rmdir()
            except OSError:
                pass

        allsky_shared.log(
            4, "Rotate Image: generated data cleaned up"
        )

    except Exception as e:
        allsky_shared.log(
            0, f"Rotate Image cleanup warning: {e}"
        )
