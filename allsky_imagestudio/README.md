# Allsky Image Studio v0.3.5

Live histogram, manual stretches and automatic post-processing for the day and night capture flows, with optional single-frame denoise and sharpening. The layout follows Rotate Image: a **Live Preview** and **Histogram** on the left, **Image Adjustments** and **Flow Settings** on the right, with the Allsky color palette. The module tabs are **Live Preview**, **Flow Settings** and **Guide**.

## Installation

Select this repository and branch in Allsky Developer Options, then install Image Studio from the Allsky Package Manager. Run only one installation of this module.

## Quick Start

1. Under **Daytime Capture** or **Nightime Capture**, place **Image Studio** after star/meteor analysis and **Rotate Image** and before **Overlay** and **Save Image**. Day and night keep independent settings.
2. In **Flow Settings**, enable **Publish Flow Preview**. Keep **Process Output Image** off until you are happy with the preview. Click **Save**, then **Save Flow**. The relevant flow must be capturing for a fresh preview to appear.
3. **Manual**: choose a stretch, set black point, white point, digital exposure (EV) and, for color cameras, RGB multipliers. Type values beside the sliders (a decimal point or comma works). Typing a tone value switches to a manual preview without changing the saved processing mode. **Show Original** compares against the same frame before Image Studio. Click **Save** in the module dialog, then **Save Flow** in Allsky. The **Guide** tab has an in-module quick start. **Cancel** discards preview changes. Preview-only changes do not write to the flow.
4. **Automatic**: the module estimates levels, digital EV, stretch and color balance from the current image. Check **Show effective automatic profile** to see what the processor used. The live preview displays the reported exposure and gain where available.
5. Turn on **Process Output Image** and save the flow when ready. Allsky then saves new frames with the stretch in its normal archive. Existing archive images are not rewritten.

## Experimental Night Contrast Guard

Off by default. To try it without changing archived output, open the night module's native **Flow Settings** tab, choose **Automatic**, enable **Night Contrast Guard (Experimental)** and **Publish Flow Preview**, and turn **Process Output Image** off before saving the flow. Existing manual and daytime processing do not change.

The guard learns a reference from a night frame with enough compact detail, then looks for a sustained loss of star-like detail plus a flatter or brighter background. Several agreeing frames are needed to engage or release. When active it gradually limits positive digital EV and stretch strength; it does not apply any spatial correction or extra color changes. No change until there is a usable reference. The preview status says what the guard is doing. This is a conservative image-based heuristic, not a fog detector or a weather feed.

## Detail Filters

**Denoise** and **Sharpen** are independently adjustable in the live preview by typing beside their sliders. Both are off (0%) by default, including on upgrade. They work with Manual and Automatic, with separate day and night settings. To try them without changing new archives, leave **Process Output Image** off and use **Show Original** to compare the same frame. Start at about 20–30% Denoise and leave Sharpen off initially.

Denoise reduces small local variations before stretch and leaves strong edges and bright points largely alone; even at low settings, some faint details can change. Sharpen boosts stronger edges by a limited amount after stretch; it does not recover focus or remove fog. Neither uses neighboring frames. Stars and meteor analysis modules should stay before Image Studio. The browser approximates the Pi output at reduced resolution; confirm subtle changes in full-resolution saved output.

## Notes

- The live preview reports measured Pi milliseconds for the same frame: automatic processing (including Contrast Guard when enabled), output denoise, stretch and sharpening, and their sum. It excludes capture, preview encoding, and saving. Disabled filters and output passes in preview-only mode have no Pi timing.
- True exposure and camera gain remain controlled by Allsky. Image Studio cannot recover highlights already clipped in the camera. It holds its current automatic profile when the input is unsuitable or suddenly changes.
- The display uses a bounded 8-bit snapshot before the stretch, with a maximum size of 900 × 600. Full-resolution processing preserves the capture's bit depth and image geometry. The RGB sliders do not affect monochrome output.
- The edge filter and clipping readout are preview tools, not camera controls. Automatic processing uses its own central sample and avoids sudden profile changes. It does not use a weather API.
- Enable the published preview on a private WebUI only. The module updates one file per active flow at most every 12 seconds.
