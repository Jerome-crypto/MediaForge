"""Brand settings schema tests."""
from app.schemas.video import BrandSettings


def test_brand_settings_music_fields():
    brand = BrandSettings(
        logo_path="uploads/logo.png",
        music_path="music/bg.mp3",
        music_volume=0.4,
    )
    assert brand.music_path == "music/bg.mp3"
    assert brand.music_volume == 0.4
