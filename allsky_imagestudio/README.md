# Allsky Image Studio v0.3.2

Live histogram, manual stretches and automatic post-processing for the day and night capture flows. The layout follows Rotate Image: a **Live Preview** and **Histogram** on the left, **Image Adjustments** and **Flow Settings** on the right, with the Allsky color palette.

## Installation

Select this repository and branch in Allsky Developer Options, then install Image Studio from the Allsky Package Manager. Run only one installation of this module.

## Quick Start

1. Under **Daytime Capture** or **Nightime Capture**, place **Image Studio** after star/meteor analysis and **Rotate Image** and before **Overlay** and **Save Image**. Day and night keep independent settings.
2. In **Flow Settings**, enable **Publish Flow Preview**. Keep **Process Output Image** off until you are happy with the preview. Click **Save**, then **Save Flow**. The relevant flow must be capturing for a fresh preview to appear.
3. **Manual**: choose a stretch, set black point, white point, digital exposure (EV) and, for color cameras, RGB multipliers. **Show Original** compares against the same frame before Image Studio. Choose **Copy to Module Settings**, click **Save**, then **Save Flow**. Preview-only changes do not write to the flow.
4. **Automatic**: the module estimates levels, digital EV, stretch and color balance from the current image. Check **Show effective automatic profile** to see what the processor used. The live preview displays the reported exposure and gain where available.
5. Turn on **Process Output Image** and save the flow when ready. Allsky then saves new frames with the stretch in its normal archive. Existing archive images are not rewritten.

## Notes

- True exposure and camera gain remain controlled by Allsky. Image Studio cannot recover highlights already clipped in the camera. It holds its current automatic profile when the input is unsuitable or suddenly changes.
- The display uses a bounded 8-bit snapshot before the stretch, with a maximum size of 900 × 600. Full-resolution processing preserves the capture's bit depth and image geometry. The RGB sliders do not affect monochrome output.
- The edge filter and clipping readout are preview tools, not camera controls. Automatic processing uses its own central sample and avoids sudden profile changes. It does not use a weather API.
- Enable the published preview on a private WebUI only. The module updates one file per active flow at most every 12 seconds.
