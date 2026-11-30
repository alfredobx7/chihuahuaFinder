from pathlib import Path

import torch
from PIL import Image, ImageOps
from torch import nn
from torchvision import transforms as T
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

ROOT = Path(__file__).resolve().parents[1]
MODEL_FILE = ROOT / "chihuahua.pt"
WEIGHTS = MobileNet_V3_Small_Weights.DEFAULT
SAFE_IMAGE_FORMATS = ("JPEG", "PNG", "WEBP", "BMP")
normalize = T.Normalize(WEIGHTS.transforms().mean, WEIGHTS.transforms().std)
preprocess = T.Compose([T.Resize((224, 224)), T.ToTensor(), normalize])


def build_model(pretrained):
    net = mobilenet_v3_small(weights=WEIGHTS if pretrained else None)
    net.classifier[3] = nn.Linear(net.classifier[3].in_features, 1)
    return net


class TooManyPixels(ValueError):
    pass


def load_image(source, max_pixels=None):
    with Image.open(source, formats=SAFE_IMAGE_FORMATS) as img:
        if max_pixels is not None and img.width * img.height > max_pixels:
            raise TooManyPixels(f"{img.width} x {img.height} pixels is more than {max_pixels}")
        return ImageOps.exif_transpose(img).convert("RGB")


def load_model(path=MODEL_FILE):
    net = build_model(pretrained=False)
    net.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    return net.eval()


@torch.no_grad()
def predict(net, img):
    return torch.sigmoid(net(preprocess(img).unsqueeze(0))).item()
