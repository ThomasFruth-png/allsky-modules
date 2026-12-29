import cv2
import math
import re
import weakref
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
        "description": "Interactive image rotation, circular mask, a preview compass guide, dynamic camera resolution, selectable interpolation and performance statistics.",
        "module": "allsky_rotate",
        "docs": "docs/allsky_modules/extra/rotate_image.html?v=1.0.0-dev.5.1-guide-6",
        "version": "v1.0.0-dev.5.1",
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
            "center_calibrated": "0",
            "mask_enabled": "0",
            "mask_diameter": "3300",
            "mask_color": "#000000",
            "mask_offset_x": "0",
            "mask_offset_y": "0",
            "swap_ew": "0",
            "compass_language": "en",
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
            "mask_color": {
                "required": "true",
                "description": "Mask Colour",
                "help": "Hex RGB colour outside the circular mask. Default: #000000."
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
                "help": "0 = normal, 1 = swapped. Applies only to the Compass Guide."
            },
            "compass_language": {
                "required": "true",
                "description": "Compass Language",
                "help": "Use Compass Language in Live Preview. Default: English."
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
            "v1.0.0-dev.1": [
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Initial development release for AllskyTeam."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Interactive live preview with manual image rotation."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Optional calibrated rotation around the optical center."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Automatic fallback to manual rotation when calibration is unavailable or invalid."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Automatic camera resolution detection, camera presets and custom resolutions."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Support for square and rectangular image formats."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Adjustable circular mask with independent horizontal and vertical offsets."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Customizable compass overlay with English and German direction labels."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Support for 8-bit and 16-bit monochrome and color images."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Anti-aliased compass rendering for 16-bit images."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Selectable nearest-neighbor, linear, cubic and Lanczos interpolation."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Independent RAM-based daytime and nighttime performance statistics."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Import settings from the opposite enabled flow."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Native Allsky light and dark theme support."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Integrated Allsky documentation."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Rotation angle and center published for downstream modules."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Safe cleanup of generated files."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Automated regression suite with 84 passing test groups."
                }
            ],
            "v1.0.0-dev.2": [
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Clarified the two-step saving process in the WebUI, README and module documentation using the native Allsky button labels."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Added native Variables tab support without additional persistent data writes."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Added optional calibrated image centering using a single affine transformation."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Published horizontal and vertical translation variables for downstream coordinate transformations."
                }
            ],
            "v1.0.0-dev.3": [
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Added native Extra Data publication for the latest successful rotation and translation."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Reduced storage writes through change detection and a 300-second refresh interval."
                }
            ],
            "v1.0.0-dev.4": [
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Fixed the settings dialog layout at narrow widths and browser zoom levels. Live Preview and Rotation stack when space is limited and align side by side on wider screens. The North Alignment dialog reserves space for the photo while it loads, so the window no longer jumps."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Added the North Alignment wizard with archive photo preview, actual capture dates across midnight, and integrated fisheye plate solving. Successful solves are saved only after confirmation. A successful real solve selects North Up in the current draft. Saving the new calibration or choosing Keep Current Calibration preserves that selection; cancelling with Esc restores the previous mode."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Added Calibration History with dated entries, restore confirmation and deduplicated backups."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Added Detect Image Circle with a +5 px default edge margin, a red preview outline on success, adjustable offsets and a separate Use Suggested Mask step. The outline starts off and turns on when the diameter is changed manually. Preview Mask starts on when Circular Mask is enabled and can be toggled for comparison. Detect Image Circle enables the mask in the draft and restores its previous state if detection fails or the suggestion is discarded."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Added configurable mask colour and support for matching it in compatible Add Border to Image versions."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Kept the compass as a multilingual preview guide only. Removed saved compass rendering, turned preview guides off when reopening the dialog, and clarified that Show Outline never appears in saved images."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Processing Performance now follows the active Daytime or Nighttime capture by default, with manual selection still available for comparison."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Marked calibrated centering as Advanced. It remains off by default. Added a compatibility warning for downstream modules that do not account for AS_ROTATETX and AS_ROTATETY."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Updated the English user guide for the new layout, archive calibration, circular mask and performance controls. Documented the stable photo area during loading, the Day/Night import save steps, and the difference between native Extra Data and current-frame variables."
                }
            ],
            "v1.0.0-dev.5.1": [
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Store preview images in module data and temporary statistics and geometry outside the Website directory. Remove legacy generated Website files on upgrade to fix FTP compatibility."
                }
            ],
            "v1.0.0-dev.5": [
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Added English video guides for North Up, Circular Mask and Flow Settings Import to the User Guide, with Watch guide buttons in the corresponding Rotate Image panels."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Made the North Alignment result more compact, with a green North found status, visible confirmation buttons, a Change photo action, and clearer instructions for saving North Up."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Live Preview shows when the displayed picture was last updated. Before a picture is available, the preview shows Waiting for picture."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "The Package Manager now installs the Rotate Image archive helper and English User Guide. Photos and previews use the standard Allsky archive and work without the solver; Find North reports missing requirements separately and works without credentials on a direct local connection when Allsky login is off. The Variables table now wraps text within the settings dialog at narrow widths."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Starting Detect Image Circle enables the mask in the draft; failed or discarded detection restores the previous switch state."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Added an Archive filter that uses the configured JPEG or PNG filename in Auto. Search for part of a different name without typing the extension. No matches preserve the current photo selection; Use Auto resets the filter."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Made Archive filter a visible button with an Auto or Custom indicator. Opening it does not resize the calibration dialog or shift the photo preview."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Added Choose photo from PC for JPEG or PNG files up to 16 MB. The original capture time is taken from the filename when recognised or entered in Pi local time. Photos are sent only on Find North and are not added to the archive. Dismissing the file picker leaves calibration setup open."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Kept the pending Circular Mask fill aligned with its red outline when switching between Manual Rotation and North Up. Center Mask and manual offsets dismiss the pending proposal."
                },
                {
                    "author": "ThomasFruth-png",
                    "authorurl": "https://github.com/ThomasFruth-png",
                    "changes": "Updated the English guide with archive search, PC photo requirements and the unchanged save-confirmation workflow."
                }
            ]
        }
    }


    @staticmethod
    def statistics_directory():
        directory = Path(allsky_shared.ALLSKY_TMP) / "rotate-image"
        directory.mkdir(mode=0o755, exist_ok=True)
        if directory.is_symlink() or directory.stat().st_uid != os.getuid():
            raise OSError("Invalid Rotate Image statistics directory")
        return directory

    @staticmethod
    def preview_directory():
        myfiles = allsky_shared.get_environment_variable("ALLSKY_MYFILES_DIR")
        if not myfiles:
            raise OSError("Allsky myFiles path unavailable")
        directory = Path(myfiles) / "modules/moduledata/data/allsky_rotate/images"
        if directory.is_symlink() or not directory.is_dir():
            raise OSError("Invalid Rotate Image preview directory; reinstall the module")
        if directory.resolve() != directory.absolute():
            raise OSError("Linked Rotate Image preview directory")
        return directory

    def update_image_geometry(
        self, image, calibration=None, calibration_reason=None
    ):
        try:
            height, width = image.shape[:2]

            target = self.statistics_directory() / "rotation_geometry.json"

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
            target = self.preview_directory() / "rotation_preview.jpg"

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
                temp.chmod(0o644)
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

        # Match Add Border's channel values; only change pixels outside the circle.
        color = str(self.get_param("mask_color", "#000000", str)).strip()
        if re.fullmatch(r"#[0-9a-fA-F]{3}", color):
            color = "#" + "".join(c * 2 for c in color[1:])
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            color = "#000000"
        bgr = tuple(int(color[i:i + 2], 16) for i in (5, 3, 1))
        if image.ndim == 2 or image.shape[2] == 1:
            fill = bgr[0]
        elif image.shape[2] == 4:
            fill = (*bgr, int(np.iinfo(image.dtype).max) if np.issubdtype(image.dtype, np.integer) else 1)
        else:
            fill = bgr
        image[mask != 0] = fill
        self._mask_border = (bgr, (center_x, center_y, radius))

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

            filename = f"rotation_performance_{flow}.json"
            target = self.statistics_directory() / filename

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
                        "version": "v1.0.0-dev.5.1",
                        "flow": flow,
                        "updated": time.time(),
                        "samples": len(history),
                        "latest": sample,
                        "statistics": summary
                    }

                    save_json(target, payload, 0o644)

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
                "center_calibrated", 0, int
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
                mask_enabled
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
                "total_ms": round(total_ms, 3),
                "rotation_ms": round(rotation_ms, 3),
                "mask_ms": round(mask_ms, 3),
                "preview_ms": round(preview_ms, 3),
                "geometry_ms": round(geometry_ms, 3),
                "overhead_ms": round(overhead_ms, 3),
                "signature": signature
            })

            display_angle = (
                (angle + 180) % 360
            ) - 180

            if mask_enabled:
                bgr, geometry = self._mask_border
                allsky_shared._rotate_mask_for_border = (weakref.ref(rotated), self.event, bgr, geometry)

            return (
                f"Rotation: {display_angle:.2f} degrees | "
                f"Mode: {effective_mode} | "
                f"Method: {effective_method} | "
                f"Mask: {'ON' if mask_enabled else 'OFF'} | "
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
    allsky_shared._rotate_mask_for_border = None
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

        stats = Path(allsky_shared.ALLSKY_TMP) / "rotate-image"
        myfiles = allsky_shared.get_environment_variable("ALLSKY_MYFILES_DIR")
        if myfiles:
            images = Path(myfiles) / "modules/moduledata/data/allsky_rotate/images"
            if images.is_dir() and not images.is_symlink() and images.resolve() == images.absolute():
                (images / "rotation_preview.jpg").unlink(missing_ok=True)

        ram_locations = (
            (stats, ("rotation_geometry.json", "rotation_performance_day.json",
                     "rotation_performance_night.json")),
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
