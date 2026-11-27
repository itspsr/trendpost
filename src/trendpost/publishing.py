"""Explicit user-context publishing. Keep an exclusive durable attempt receipt."""

import base64
import json
from pathlib import Path

from trendpost.http import key, post
from trendpost.package import Package
from trendpost.xtext.formatting import valid


def publish(folder: Path, pkg: Package, text: str, description: str) -> str:
    if not valid(text) or not description.strip() or len(description) >= 420:
        raise ValueError("Check the post length and alt text.")
    headers = {"Authorization": "Bearer " + key("X_USER_ACCESS_TOKEN")}
    root = "https://api.x.com/2"
    image = (folder / pkg.image).read_bytes()
    if len(image) >= 5_000_000:
        raise ValueError("Image exceeds size limit.")
    receipt = folder / "publish.json"
    try:
        with receipt.open("x", encoding="utf8") as f:
            json.dump({"state": "attempted", "text": text, "alt_text": description}, f)
    except FileExistsError:
        raise ValueError(
            "This package already has a publishing attempt. Check X and publish.json."
        ) from None
    upload = post(
        root + "/media/upload",
        dict(
            media=base64.b64encode(image).decode(),
            media_category="tweet_image",
            media_type="image/jpeg",
        ),
        headers,
    )
    mid = upload["data"]["id"]
    meta = post(
        root + "/media/metadata",
        {"id": mid, "metadata": {"alt_text": {"text": description}}},
        headers,
    )
    if meta.get("errors"):
        raise ValueError("X rejected media metadata.")
    result = post(root + "/tweets", {"text": text, "media": {"media_ids": [mid]}}, headers)
    ident = result["data"]["id"]
    temp = folder / "publish.tmp"
    temp.write_text(
        json.dumps(
            dict(state="posted", id=ident, text=text, alt_text=description), ensure_ascii=False
        ),
        "utf8",
    )
    temp.replace(receipt)
    return ident
