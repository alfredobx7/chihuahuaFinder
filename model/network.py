"""Delad kod: nätverket, bildladdning och prediktion."""
from pathlib import Path

import torch
from PIL import Image, ImageOps
from torch import nn
from torchvision import transforms as T
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

ROOT = Path(__file__).resolve().parents[1]
MODEL_FILE = ROOT / "chihuahua.pt"
WEIGHTS = MobileNet_V3_Small_Weights.DEFAULT
# Pillow kan starta andra program för vissa format (EPS), och bilderna kommer från nätet.
FORMATS = ("JPEG", "PNG", "WEBP", "BMP")
# Grundvikterna är tränade med just dessa värden; andra ger sämre svar utan felmeddelande.
normalize = T.Normalize(WEIGHTS.transforms().mean, WEIGHTS.transforms().std)
# Krymper hela bilden i stället för att beskära, så hundar vid kanten syns.
preprocess = T.Compose([T.Resize((224, 224)), T.ToTensor(), normalize])


def build_model(pretrained):
    net = mobilenet_v3_small(weights=WEIGHTS if pretrained else None)
    # Originalet svarar med 1000 klasser. Vi har en enda fråga: chihuahua eller inte.
    net.classifier[3] = nn.Linear(net.classifier[3].in_features, 1)
    return net


def load_image(source):
    """Öppnar en bild, vänder den rätt (mobilfoton) och gör den till RGB."""
    with Image.open(source, formats=FORMATS) as img:
        return ImageOps.exif_transpose(img).convert("RGB")


def load_model(path=MODEL_FILE):
    net = build_model(pretrained=False)
    # weights_only: annars kan en utbytt modellfil köra kod när den öppnas.
    net.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    return net.eval()


@torch.no_grad()
def predict(net, img):
    """Sannolikheten (0-1) att bilden är en chihuahua."""
    return torch.sigmoid(net(preprocess(img).unsqueeze(0))).item()
