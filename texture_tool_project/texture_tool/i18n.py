"""Interface texts in English and Turkish.

All code, commands and console output of the project are English. The only
Turkish text lives in this file, as translation data for the graphical
interface (gui.py), which can switch between the two languages while running.

Usage:  translate("en", "status_saved", files="a.png, b.png")
"""

import locale

LANGUAGES = {"en": "English", "tr": "Türkçe"}
DEFAULT_LANGUAGE = "en"

STRINGS = {
    # ------------------------------------------------------------------ English
    "en": {
        "title": "Game Texture Tool",
        "language_label": "Language:",
        "status_ready": "Ready.",
        "status_error": "Error: {error}",
        "error_title": "Error",

        "tab_maps": "1. Maps",
        "tab_steps": "2. Pipeline Steps",
        "tab_preview": "3. Light Preview",
        "tab_tiling": "4. Tiling Check",
        "tab_tests": "5. Tests",
        "tab_verify": "6. OpenCV Verification",
        "tab_unity": "7. Using in Unity",

        # 1. Maps
        "input_image": "Input image",
        "choose_image": "Choose image…",
        "sample_stone": "Sample stone texture",
        "no_image": "(no image)",
        "input_info": "{name}  ({w}x{h})",
        "parameters": "Parameters",
        "normal_strength": "Normal strength",
        "lighting_sigma": "Lighting removal σ\n(empty = automatic)",
        "scale_sigmas": "Scale sigmas",
        "scale_weights": "Scale weights",
        "ao_sigma": "AO sigma",
        "opt_remove_lighting": "Remove lighting",
        "opt_tile": "Tileable (tile, wrap padding)",
        "opt_invert": "Invert height",
        "opt_flip_y": "Flip Y (DirectX / Unreal)",
        "opt_save_ao": "Also save the AO map",
        "generate": "Generate maps",
        "save_to_folder": "Save to folder…",
        "unity_hint": "For Unity / Godot keep Flip Y off. Details are in the 'Using in Unity' tab.",
        "map_original": "Original",
        "map_height": "Height map",
        "map_normal": "Normal map",
        "map_ao": "Ambient occlusion",
        "dlg_choose_image": "Choose a material image",
        "filetype_images": "Images",
        "filetype_all": "All files",
        "err_open_image": "Could not open the image",
        "err_numeric": "A numeric field has an invalid value.",
        "err_scale_count": "Scale sigmas and scale weights must have the same count.",
        "param_error_title": "Parameter error",
        "no_image_title": "No image",
        "no_image_msg": "Choose an image first.",
        "status_computing": "Computing the maps…",
        "progress_title": "Generating maps…",
        "progress_percent": "{percent}%",
        "stage_gray": "Grayscale",
        "stage_lighting": "Removing lighting",
        "stage_equalize": "Histogram equalization",
        "stage_scale": "Multi-scale detail (σ={sigma})",
        "stage_normal": "Normal map",
        "stage_ao": "Ambient occlusion",
        "stage_sobel": "Sobel gradients",
        "stage_preview": "Preparing the preview",
        "time_info": "{w}x{h} image processed in {seconds:.2f} s (height + normal + AO).",
        "status_maps_ready": "Maps are ready. The other tabs were updated.",
        "no_maps_title": "No maps",
        "no_maps_msg": "Generate the maps first.",
        "dlg_output_folder": "Output folder",
        "status_saved": "Saved: {files}",
        "saved_title": "Saved",

        # 2. Pipeline steps
        "steps_intro": "How the height map and the normal map are produced, step by step. Every image "
                       "is the output of the previous step. When you change the parameters in the "
                       "'Maps' tab and generate again, this tab is updated too.",
        "step_original_title": "Original",
        "step_original_desc": "The input image (color).",
        "step_gray_title": "Grayscale",
        "step_gray_desc": "0.299R + 0.587G + 0.114B. Height is a single number, so color is reduced "
                          "to one channel; assumption: bright = high.",
        "step_lighting_title": "Lighting removed",
        "step_lighting_desc": "Image − Gaussian(σ={sigma}) + mean. Slowly changing light/shadow is "
                              "removed, the texture stays (high-pass filter).",
        "step_hist_before_title": "Histogram (before equalization)",
        "step_hist_before_desc": "Brightness values may be squeezed into a narrow range.",
        "step_equalized_title": "Histogram equalized",
        "step_equalized_desc": "Brightness is spread over 0-255 with the cumulative histogram (CDF); "
                               "contrast increases.",
        "step_hist_after_title": "Histogram (after equalization)",
        "step_hist_after_desc": "Values are spread over the whole range (CDF roughly linear).",
        "step_scale_title": "Scale σ={sigma} (weight {weight})",
        "step_scale_desc": "A small σ carries fine roughness, a large σ carries the overall shape of the stone.",
        "step_height_title": "Height map",
        "step_height_desc": "Weighted sum of the scales, normalized to 0-1.",
        "step_height_desc_inverted": "Weighted sum of the scales, normalized to 0-1 and inverted.",
        "step_gx_title": "Sobel gx",
        "step_gx_desc": "Right − left: horizontal slope. Gray = flat, light = rising to the right.",
        "step_gy_title": "Sobel gy",
        "step_gy_desc": "Top − bottom: vertical slope (Y up, OpenGL style). Light = rising upward.",
        "step_normal_title": "Normal map",
        "step_normal_desc": "n = normalize(−gx·{strength}, −gy·{strength}, 1), color = (n·0.5+0.5)·255. "
                            "A flat surface is the blue (128,128,255).",
        "step_normal_flipped": " Y flipped (DirectX).",
        "step_ao_title": "Ambient occlusion",
        "step_ao_desc": "Places where Gaussian(σ={sigma}) − height > 0 are pits; they are shown dark.",

        # 3. Light preview
        "mode_1": "1  Texture × lighting",
        "mode_2": "2  Normal map only",
        "mode_3": "3  Height map only",
        "mode_4": "4  Comparison",
        "preview_help": "Move the mouse over the image: the light comes from the direction of the mouse "
                        "(center = from above). Lighting is computed with Lambert: brightness = "
                        "max(0, n · L). In the comparison, the left side is the plain texture without "
                        "maps (flat normal) and the right side has the normal map and the AO derived "
                        "from the height map, under the same light. Keys 1-4 change the mode.",
        "preview_no_maps": "Generate the maps first.",
        "light_info": "light = ({x:+.2f}, {y:+.2f}, {z:+.2f})",
        "preview_plain": "Plain texture (no maps)",
        "preview_mapped": "With normal + height (AO)",

        # 4. Tiling check
        "tile_original": "Original",
        "tile_height": "Height",
        "tile_normal": "Normal",
        "tile_ao": "AO",
        "repeat": "   Repeat:",
        "tiling_help": "The selected map is laid out side by side and one below the other. For the seam "
                       "to be invisible when the texture repeats in a game, 'Tileable (tile)' must be "
                       "on in the 'Maps' tab: then the edge padding of the convolutions is 'wrap' (a "
                       "kernel that goes past the right edge looks at the pixels on the left). When it "
                       "is off, 'reflect' is used and the edges can leave a mark. (If the input image "
                       "itself is not tileable, the seam is visible in the original too.)",
        "tiling_info": "{n}x{n} tiling  —  tile mode: {mode}",
        "tile_on": "ON (wrap)",
        "tile_off": "OFF (reflect)",

        # 5. Tests
        "run_tests": "Run the tests",
        "tests_intro": "test_operations.py: grayscale, convolution (against a double-loop reference), "
                       "Gaussian, Sobel, normal map, tile, histogram, AO, preview computations and speed.",
        "tests_running": "Tests are running…",
        "tests_all_passed": "All tests passed ({passed}/{total}).",
        "tests_some_failed": "Some tests failed ({passed}/{total} passed).",
        "tests_no_summary": "The test run ended without a summary (exit code {code}).",

        # 6. OpenCV verification
        "run_verify": "Run the verification",
        "verify_intro": "The hand-written operations are compared with OpenCV's ready-made functions on "
                        "the same input. OpenCV is used only here; it is not in the main code.",
        "accuracy_title": "Accuracy (256x256 random image)",
        "speed_title": "Speed (best of 3 runs)",
        "col_operation": "Operation",
        "col_largest_diff": "Largest difference",
        "col_tolerance": "Tolerance",
        "col_result": "Result",
        "col_note": "Note",
        "col_size": "Size",
        "col_our_code": "Our code",
        "col_opencv": "OpenCV",
        "col_ratio": "Ratio",
        "result_pass": "PASS",
        "result_fail": "FAIL",
        "verify_note": "Ratio = our time / OpenCV time. OpenCV is written in C++ and optimized with SIMD "
                       "processor instructions; our code is readable NumPy. Same results, different "
                       "speed. For Sobel our gy = −OpenCV gy, because we take Y as positive upward for "
                       "OpenGL normal maps.",
        "verify_no_cv2": "OpenCV (cv2) is not installed; verification skipped. To install: "
                         "pip install opencv-python",
        "verify_accuracy_running": "OpenCV {version}: computing accuracy…",
        "verify_speed_running": "Accuracy is done. Measuring speed (can take 10-20 s)…",
        "verify_done": "Verification finished.",

        # 7. Using in Unity
        "unity_sections": [
            ("Importing into Unity", [
                "1. Normal map (_normal.png): in the Inspector set Texture Type = Normal map, Apply.",
                "2. Height map (_height.png): turn off sRGB (Color Texture); this is data, not color.",
                "3. AO (_ao.png): sRGB off.",
                "4. Material (Built-in Standard or URP/HDRP Lit): Albedo = the original texture, "
                "Normal Map = _normal.png, Height Map = _height.png (start with parallax ≈ 0.02), "
                "Occlusion = _ao.png.",
                "5. If the texture will repeat, generate with 'Tileable (tile)' and increase Tiling "
                "in the material.",
            ]),
            ("Normal map direction", [
                "Unity and Godot expect the OpenGL style (green = up): the default output is correct.",
                "Unreal Engine expects the DirectX style: turn on 'Flip Y (DirectX / Unreal)'.",
            ]),
            ("Limitations", [
                "• Real depth cannot be recovered from a single photo; brightness is interpreted as height.",
                "• Color and height do not always agree (light mortar, dark stains). 'Invert height' "
                "only inverts the whole image.",
                "• Hard shadows in the photo are taken for pits; lighting removal only removes "
                "large-scale gradients.",
                "• The silhouette stays flat: normal and parallax only change the lighting, not the geometry.",
                "• The AO is a simple approximation, not real ray-based ambient occlusion.",
            ]),
        ],
    },

    # ------------------------------------------------------------------ Turkish
    "tr": {
        "title": "Oyun Doku Aracı",
        "language_label": "Dil:",
        "status_ready": "Hazır.",
        "status_error": "Hata: {error}",
        "error_title": "Hata",

        "tab_maps": "1. Haritalar",
        "tab_steps": "2. İşlem Adımları",
        "tab_preview": "3. Işık Önizleme",
        "tab_tiling": "4. Döşeme Kontrolü",
        "tab_tests": "5. Testler",
        "tab_verify": "6. OpenCV Doğrulama",
        "tab_unity": "7. Unity'de Kullanım",

        # 1. Haritalar
        "input_image": "Girdi görseli",
        "choose_image": "Görsel seç…",
        "sample_stone": "Örnek taş dokusu",
        "no_image": "(görsel yok)",
        "input_info": "{name}  ({w}x{h})",
        "parameters": "Parametreler",
        "normal_strength": "Normal şiddeti",
        "lighting_sigma": "Işık temizleme σ\n(boş = otomatik)",
        "scale_sigmas": "Ölçek sigmaları",
        "scale_weights": "Ölçek ağırlıkları",
        "ao_sigma": "AO sigması",
        "opt_remove_lighting": "Aydınlatmayı temizle",
        "opt_tile": "Döşenebilir (tile, wrap dolgu)",
        "opt_invert": "Yüksekliği ters çevir",
        "opt_flip_y": "Y ters (DirectX / Unreal)",
        "opt_save_ao": "AO haritasını da kaydet",
        "generate": "Haritaları üret",
        "save_to_folder": "Klasöre kaydet…",
        "unity_hint": "Unity / Godot için Y ters kapalı kalmalı. Ayrıntılar 'Unity'de Kullanım' sekmesinde.",
        "map_original": "Orijinal",
        "map_height": "Height map",
        "map_normal": "Normal map",
        "map_ao": "Ambient occlusion",
        "dlg_choose_image": "Materyal görseli seç",
        "filetype_images": "Görseller",
        "filetype_all": "Tümü",
        "err_open_image": "Görsel açılamadı",
        "err_numeric": "Sayısal alanlarda geçersiz değer var.",
        "err_scale_count": "Ölçek sigmaları ve ağırlıkları aynı sayıda olmalı.",
        "param_error_title": "Parametre hatası",
        "no_image_title": "Görsel yok",
        "no_image_msg": "Önce bir görsel seçin.",
        "status_computing": "Haritalar hesaplanıyor…",
        "progress_title": "Haritalar üretiliyor…",
        "progress_percent": "%{percent}",
        "stage_gray": "Gri tonlama",
        "stage_lighting": "Aydınlatma temizleniyor",
        "stage_equalize": "Histogram eşitleme",
        "stage_scale": "Çok ölçekli detay (σ={sigma})",
        "stage_normal": "Normal map",
        "stage_ao": "Ambient occlusion",
        "stage_sobel": "Sobel gradyanları",
        "stage_preview": "Önizleme hazırlanıyor",
        "time_info": "{w}x{h} görsel {seconds:.2f} sn'de işlendi (height + normal + AO).",
        "status_maps_ready": "Haritalar hazır. Diğer sekmeler güncellendi.",
        "no_maps_title": "Harita yok",
        "no_maps_msg": "Önce haritaları üretin.",
        "dlg_output_folder": "Çıktı klasörü",
        "status_saved": "Kaydedildi: {files}",
        "saved_title": "Kaydedildi",

        # 2. İşlem adımları
        "steps_intro": "Height map ve normal map'in nasıl üretildiği, adım adım. Her görsel bir önceki "
                       "adımın çıktısıdır. Parametreleri 'Haritalar' sekmesinde değiştirip yeniden "
                       "üretince burası da güncellenir.",
        "step_original_title": "Orijinal",
        "step_original_desc": "Girdi görseli (renkli).",
        "step_gray_title": "Gri tonlama",
        "step_gray_desc": "0.299R + 0.587G + 0.114B. Yükseklik tek sayı olduğu için renk tek kanala "
                          "indirildi; parlak = yüksek varsayımı.",
        "step_lighting_title": "Aydınlatma temizlendi",
        "step_lighting_desc": "Görsel − Gaussian(σ={sigma}) + ortalama. Yavaş değişen ışık/gölge "
                              "silindi, doku kaldı (yüksek geçiren filtre).",
        "step_hist_before_title": "Histogram (eşitleme öncesi)",
        "step_hist_before_desc": "Parlaklıklar dar bir aralığa sıkışmış olabilir.",
        "step_equalized_title": "Histogram eşitlendi",
        "step_equalized_desc": "Birikimli histogram (CDF) ile parlaklıklar 0-255'e yayıldı; kontrast arttı.",
        "step_hist_after_title": "Histogram (eşitleme sonrası)",
        "step_hist_after_desc": "Değerler tüm aralığa yayıldı (CDF yaklaşık doğrusal).",
        "step_scale_title": "Ölçek σ={sigma} (ağırlık {weight})",
        "step_scale_desc": "Küçük σ ince pürüzü, büyük σ taşın genel şeklini taşır.",
        "step_height_title": "Height map",
        "step_height_desc": "Ölçeklerin ağırlıklı toplamı, 0-1'e normalize edildi.",
        "step_height_desc_inverted": "Ölçeklerin ağırlıklı toplamı, 0-1'e normalize edildi ve ters çevrildi.",
        "step_gx_title": "Sobel gx",
        "step_gx_desc": "Sağ − sol: yatay eğim. Gri = düz, açık = sağa doğru yükseliyor.",
        "step_gy_title": "Sobel gy",
        "step_gy_desc": "Üst − alt: dikey eğim (Y yukarı, OpenGL tarzı). Açık = yukarı yükseliyor.",
        "step_normal_title": "Normal map",
        "step_normal_desc": "n = normalize(−gx·{strength}, −gy·{strength}, 1), renk = (n·0.5+0.5)·255. "
                            "Düz yüzey (128,128,255) mavisi.",
        "step_normal_flipped": " Y ters (DirectX).",
        "step_ao_title": "Ambient occlusion",
        "step_ao_desc": "Gaussian(σ={sigma}) − height > 0 olan yerler çukurdur, koyu gösterilir.",

        # 3. Işık önizleme
        "mode_1": "1  Doku × aydınlatma",
        "mode_2": "2  Sadece normal map",
        "mode_3": "3  Sadece height map",
        "mode_4": "4  Karşılaştırma",
        "preview_help": "Fareyi görselin üstünde gezdirin: ışık fare yönünden gelir (ortada = tepeden). "
                        "Aydınlatma Lambert ile hesaplanır: parlaklık = max(0, n · L). Karşılaştırmada "
                        "solda haritasız sade doku (düz normal), sağda normal map + height'tan türetilen "
                        "AO eklenmiş hali aynı ışık altında. Klavyede 1-4 ile mod değişir.",
        "preview_no_maps": "Önce haritaları üretin.",
        "light_info": "ışık = ({x:+.2f}, {y:+.2f}, {z:+.2f})",
        "preview_plain": "Sade doku (haritasız)",
        "preview_mapped": "Normal + height (AO) eklenmiş",

        # 4. Döşeme kontrolü
        "tile_original": "Orijinal",
        "tile_height": "Height",
        "tile_normal": "Normal",
        "tile_ao": "AO",
        "repeat": "   Tekrar:",
        "tiling_help": "Seçilen harita yan yana ve alt alta dizilir. Oyunda doku tekrarlandığında ek "
                       "yeri görünmemesi için 'Haritalar' sekmesinde 'Döşenebilir (tile)' açık olmalı: "
                       "o zaman konvolüsyonlarda kenar dolgusu 'wrap' olur (sağdan taşan çekirdek "
                       "soldaki piksellere bakar). Kapalıyken 'reflect' kullanılır ve kenarlarda iz "
                       "kalabilir. (Girdi görselinin kendisi döşenebilir değilse orijinalde de ek yeri "
                       "görünür.)",
        "tiling_info": "{n}x{n} döşeme  —  tile modu: {mode}",
        "tile_on": "AÇIK (wrap)",
        "tile_off": "KAPALI (reflect)",

        # 5. Testler
        "run_tests": "Testleri çalıştır",
        "tests_intro": "test_operations.py: gri tonlama, konvolüsyon (çift döngülü referansla), "
                       "Gaussian, Sobel, normal map, tile, histogram, AO, önizleme hesapları ve hız.",
        "tests_running": "Testler çalışıyor…",
        "tests_all_passed": "Tüm testler geçti ({passed}/{total}).",
        "tests_some_failed": "Başarısız test var ({passed}/{total} geçti).",
        "tests_no_summary": "Test çalışması özet vermeden bitti (çıkış kodu {code}).",

        # 6. OpenCV doğrulama
        "run_verify": "Doğrulamayı çalıştır",
        "verify_intro": "Elle yazılan işlemler OpenCV'nin hazır fonksiyonlarıyla aynı girdide "
                        "karşılaştırılır. OpenCV sadece burada kullanılır, ana kodda yoktur.",
        "accuracy_title": "Doğruluk (256x256 rastgele görsel)",
        "speed_title": "Hız (en iyi 3 ölçüm)",
        "col_operation": "İşlem",
        "col_largest_diff": "En büyük fark",
        "col_tolerance": "Tolerans",
        "col_result": "Sonuç",
        "col_note": "Not",
        "col_size": "Boyut",
        "col_our_code": "Bizim kod",
        "col_opencv": "OpenCV",
        "col_ratio": "Oran",
        "result_pass": "GEÇTİ",
        "result_fail": "KALDI",
        "verify_note": "Oran = bizim süre / OpenCV süresi. OpenCV C++ ile yazılmış ve SIMD işlemci "
                       "komutlarıyla optimize edilmiştir; bizim kod okunaklı NumPy'dir. Sonuçlar aynı, "
                       "hız farklı. Sobel'de bizim gy = −OpenCV gy'dir, çünkü OpenGL normal map'leri "
                       "için Y'yi yukarı pozitif aldık.",
        "verify_no_cv2": "OpenCV (cv2) kurulu değil; doğrulama atlandı. Kurmak için: "
                         "pip install opencv-python",
        "verify_accuracy_running": "OpenCV {version}: doğruluk hesaplanıyor…",
        "verify_speed_running": "Doğruluk tamam. Hız ölçülüyor (10-20 sn sürebilir)…",
        "verify_done": "Doğrulama bitti.",

        # 7. Unity'de kullanım
        "unity_sections": [
            ("Unity'ye aktarma", [
                "1. Normal map (_normal.png): Inspector'da Texture Type = Normal map, Apply.",
                "2. Height map (_height.png): sRGB (Color Texture) kutusunu kapatın; bu renk değil, veridir.",
                "3. AO (_ao.png): sRGB kapalı.",
                "4. Materyal (Built-in Standard veya URP/HDRP Lit): Albedo = orijinal doku, Normal Map = "
                "_normal.png, Height Map = _height.png (parallax ≈ 0.02 ile başlayın), Occlusion = _ao.png.",
                "5. Doku tekrarlanacaksa 'Döşenebilir (tile)' ile üretin ve materyalde Tiling'i artırın.",
            ]),
            ("Normal map yönü", [
                "Unity ve Godot OpenGL tarzı (yeşil = yukarı) bekler: varsayılan çıktı doğrudur.",
                "Unreal Engine DirectX tarzı bekler: 'Y ters (DirectX / Unreal)' seçeneğini açın.",
            ]),
            ("Sınırlılıklar", [
                "• Tek fotoğraftan gerçek derinlik çıkmaz; parlaklık yükseklik gibi yorumlanır.",
                "• Renk ile yükseklik her zaman uyuşmaz (açık renk harç, koyu lekeler). "
                "'Yüksekliği ters çevir' sadece tüm görseli çevirir.",
                "• Fotoğraftaki sert gölgeler çukur sanılır; aydınlatma temizleme sadece geniş ölçekli "
                "gradyanları siler.",
                "• Siluet düz kalır: normal ve parallax sadece ışığı değiştirir, geometriyi değil.",
                "• AO basit bir yaklaşımdır, ışın tabanlı gerçek ortam gölgesi değildir.",
            ]),
        ],
    },
}

# The verification script (verify_opencv.py) produces English operation names
# and notes. In the Turkish interface they are replaced with these; a text
# that is not listed here is shown as it is.
DATA_TEXT = {
    "tr": {
        "Grayscale": "Gri tonlama",
        "Convolution (reflect)": "Konvolüsyon (reflect)",
        "Convolution (wrap/tile)": "Konvolüsyon (wrap/tile)",
        "Gaussian blur": "Gaussian bulanıklık",
        "Sobel (gx, gy)": "Sobel (gx, gy)",
        "Sobel (gx + gy)": "Sobel (gx + gy)",
        "Histogram equalization": "Histogram eşitleme",
        "cvtColor RGB2GRAY (float32)": "cvtColor RGB2GRAY (float32)",
        "filter2D, 3 different kernels": "filter2D, 3 farklı çekirdek",
        "copyMakeBorder WRAP + filter2D": "copyMakeBorder WRAP + filter2D",
        "GaussianBlur, sigma 1 / 4 / 12": "GaussianBlur, sigma 1 / 4 / 12",
        "Sobel ksize=3; our gy = -cv2 gy": "Sobel ksize=3; bizim gy = -cv2 gy",
        "equalizeHist (uint8, rounding difference <= 1)": "equalizeHist (uint8, yuvarlama farkı <= 1)",
    },
}


def translate(language, key, **values):
    """Return the interface text for a key in the given language. A key that is
    missing in that language falls back to English, so a forgotten translation
    shows English text instead of crashing."""
    text = STRINGS.get(language, {}).get(key)
    if text is None:
        text = STRINGS[DEFAULT_LANGUAGE][key]
    return text.format(**values) if values else text


def translate_data(language, text):
    """Translate a text that comes from the verification script (operation name
    or note). Unknown texts and the English interface keep the original."""
    return DATA_TEXT.get(language, {}).get(text, text)


def system_language():
    """Guess the interface language from the operating system: Turkish if the
    system locale is Turkish, otherwise English."""
    try:
        name = (locale.getlocale()[0] or "").lower()
    except (ValueError, TypeError):
        name = ""
    return "tr" if name.startswith(("tr", "turkish")) else DEFAULT_LANGUAGE
