from PIL import Image, ImageStat
import os


def assess_visual_quality(
    image_path,
    min_width=350,
    min_height=180,
    min_area=100000,
    max_aspect_ratio=5.0,
):
    """
    Conservative quality-control check for evidence images.

    This does NOT determine whether the scientific content is correct.
    It determines whether the crop is visually suitable for inclusion
    in a presentation-quality report.
    """

    result = {
        "image_path": image_path,
        "passed": True,
        "score": 100,
        "reasons": [],
    }

    # --------------------------------------------------------
    # FILE EXISTS
    # --------------------------------------------------------

    if not image_path or not os.path.exists(image_path):

        result["passed"] = False
        result["score"] = 0
        result["reasons"].append(
            "Image file does not exist."
        )

        return result

    # --------------------------------------------------------
    # LOAD IMAGE
    # --------------------------------------------------------

    try:

        image = Image.open(image_path).convert("RGB")

    except Exception as error:

        result["passed"] = False
        result["score"] = 0
        result["reasons"].append(
            f"Image could not be opened: {error}"
        )

        return result

    width, height = image.size

    result["width"] = width
    result["height"] = height

    # --------------------------------------------------------
    # SIZE
    # --------------------------------------------------------

    if width < min_width:

        result["score"] -= 25
        result["reasons"].append(
            f"Image width is small ({width}px)."
        )

    if height < min_height:

        result["score"] -= 25
        result["reasons"].append(
            f"Image height is small ({height}px)."
        )

    if width * height < min_area:

        result["score"] -= 20
        result["reasons"].append(
            "Image contains relatively little visual area."
        )

    # --------------------------------------------------------
    # ASPECT RATIO
    # --------------------------------------------------------

    aspect = max(
        width / max(height, 1),
        height / max(width, 1),
    )

    portrait_ratio = (
        height
        /
        max(width, 1)
    )

    result["aspect_ratio"] = aspect
    result["portrait_ratio"] = portrait_ratio

    if aspect > max_aspect_ratio:

        result["score"] -= 30
        result["reasons"].append(
            "Crop has an extreme aspect ratio."
        )

    elif portrait_ratio > 1.15:
        result["score"] -= 20
        result["reasons"].append(
            "Portrait crop may be less readable than a landscape "
            "alternative on a report page."
        )

    # --------------------------------------------------------
    # BLANKNESS
    # --------------------------------------------------------

    grayscale = image.convert("L")

    stat = ImageStat.Stat(grayscale)

    mean_intensity = stat.mean[0]

    result["mean_intensity"] = mean_intensity

    # Very white images are often mostly whitespace.
    if mean_intensity > 248:

        result["score"] -= 35
        result["reasons"].append(
            "Crop appears to contain excessive whitespace."
        )

    # Tall, nearly white crops are commonly full-page prose,
    # prompt, or code screenshots. They are useful as textual
    # evidence but rarely readable as report figures.
    if (
        portrait_ratio > 1.20
        and
        mean_intensity > 238
    ):
        result["score"] -= 40
        result["reasons"].append(
            "Tall, light crop is likely text-heavy and unsuitable "
            "as a presentation figure."
        )

    # --------------------------------------------------------
    # BORDER CONTENT
    #
    # A completely blank lower border can sometimes indicate
    # excessive padding. This is intentionally conservative.
    # --------------------------------------------------------

    border_height = max(
        int(height * 0.08),
        1,
    )

    bottom = grayscale.crop(
        (
            0,
            height - border_height,
            width,
            height,
        )
    )

    bottom_mean = ImageStat.Stat(
        bottom
    ).mean[0]

    result["bottom_border_intensity"] = bottom_mean

    if bottom_mean > 252:

        result["score"] -= 10
        result["reasons"].append(
            "Large blank region detected at bottom of crop."
        )

    # --------------------------------------------------------
    # FINAL DECISION
    # --------------------------------------------------------

    result["score"] = max(
        0,
        result["score"],
    )

    result["passed"] = (
        result["score"] >= 65
    )

    if result["passed"]:

        result["reasons"].append(
            "Visual passed presentation-quality screening."
        )

    return result
