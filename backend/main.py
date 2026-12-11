import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field


logger = logging.getLogger('techdetect')
KLASOR = Path(__file__).resolve().parent
VARSAYILAN_ORIGINLER = 'http://localhost:5173,http://127.0.0.1:5173'
GIRDI_SUTUNLARI = [
    'cihaz', 'sorun_turu', 'internet_durumu', 'siklik',
    'baska_tarayicida_calisiyor', 'diger_cihazlarda_sorun', 'ram_kullanimi',
]
ALAN_ISIMLERI = {
    'cihaz': 'Cihaz',
    'sorun_turu': 'Sorun türü',
    'internet_durumu': 'İnternet bağlantısı',
    'siklik': 'Sorunun sıklığı',
    'baska_tarayicida_calisiyor': 'Başka tarayıcı denemesi',
    'diger_cihazlarda_sorun': 'Diğer cihazların durumu',
    'ram_kullanimi': 'Bellek kullanımı',
}
DEGER_ISIMLERI = {
    'bilgisayar': 'Bilgisayar', 'telefon': 'Telefon',
    'siteler_acilmiyor': 'Siteler açılmıyor',
    'gorsel_yuklenmiyor': 'Görseller yüklenmiyor', 'kasma': 'Kasma veya donma',
    'baglanti_kopuyor': 'Bağlantı kopuyor', 'ses_yok': 'Ses çalışmıyor',
    'uygulama_cokuyor': 'Uygulama çöküyor',
    'bagli': 'Bağlı ve normal', 'yavas': 'Bağlı ama yavaş', 'kopuk': 'Bağlantı yok veya kopuk',
    'surekli': 'Neredeyse her zaman', 'ara_sira': 'Ara sıra',
    'evet': 'Evet', 'hayir': 'Hayır', 'denenmedi': 'Henüz denenmedi',
}
KATEGORI_BILGISI = {
    'DNS': {
        'aciklama': 'Bazı alan adlarının çözümlenmesi veya ağın DNS ayarları sorunla ilişkili olabilir.',
        'oneriler': [
            'Aynı siteyi farklı bir ağda açmayı deneyerek sorunun ağa bağlı olup olmadığını karşılaştır.',
            'Modem ve cihazı yeniden başlatıp tekrar dene.',
            'Sorun sürerse internet sağlayıcından DNS ve bağlantı ayarlarını kontrol etmesini iste.',
        ],
    },
    'Donanim': {
        'aciklama': 'Belirtiler cihazın fiziksel bileşenleriyle ilgili bir sorun olasılığına işaret ediyor olabilir.',
        'oneriler': [
            'Önemli dosyalarını yedekle ve sorunun tekrar edip etmediğini gözlemle.',
            'Aşırı ısınma, yanık kokusu veya olağandışı ses varsa cihazı kapatıp kullanmayı bırak.',
            'Sorun devam ederse cihazı yetkili teknik servise göster; cihazı kendin açma.',
        ],
    },
    'Surucu_yazilim': {
        'aciklama': 'Sorun, işletim sistemi, sürücü veya kurulu bir yazılımla ilişkili olabilir.',
        'oneriler': [
            'Cihazı yeniden başlat ve sorunun tekrar edip etmediğini kontrol et.',
            'Güncellemeleri işletim sisteminin veya cihaz üreticisinin resmi kanallarından kontrol et.',
            'Yeni yüklenen bir uygulamadan sonra başladıysa uygulamayı geçici olarak devre dışı bırakıp karşılaştır.',
        ],
    },
    'Tarayici': {
        'aciklama': 'Belirtiler tarayıcı ayarları, uzantılar veya önbellekle ilişkili olabilir.',
        'oneriler': [
            'Sayfayı gizli pencerede veya başka bir tarayıcıda deneyerek karşılaştır.',
            'Uzantıları geçici olarak kapatıp sorunun değişip değişmediğine bak.',
            'Yalnızca etkilenen siteye ait önbellek ve çerezleri temizleyip yeniden dene.',
        ],
    },
    'Wifi_modem': {
        'aciklama': 'Sorun kablosuz bağlantı, modem veya internet sağlayıcısı tarafında olabilir.',
        'oneriler': [
            'Aynı ağdaki başka bir cihazda bağlantıyı kontrol et.',
            'Modemi güç düğmesinden kapatıp kısa süre sonra yeniden aç ve bağlantıyı tekrar dene.',
            'Birden fazla cihaz etkileniyorsa internet sağlayıcının kesinti bilgisini kontrol et; fabrika ayarlarına sıfırlama yapma.',
        ],
    },
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model = None
    app.state.sutunlar = None
    app.state.model_hatasi = None
    app.state.model_metrics = None
    try:
        app.state.model = joblib.load(KLASOR / 'model.joblib')
        app.state.sutunlar = joblib.load(KLASOR / 'sutunlar.joblib')
        if not hasattr(app.state.model, 'predict'):
            raise ValueError('Model predict metodunu desteklemiyor.')
        metrics_path = KLASOR / 'model_metrics.json'
        if metrics_path.exists():
            app.state.model_metrics = json.loads(metrics_path.read_text(encoding='utf-8'))
    except Exception as hata:
        app.state.model = None
        app.state.sutunlar = None
        app.state.model_hatasi = str(hata)
        logger.exception('Model dosyaları yüklenemedi.')
    yield


app = FastAPI(
    title='TechDetect API',
    description='Makine öğrenmesi destekli teknik sorun ön değerlendirme servisi.',
    version='2.0.0',
    lifespan=lifespan,
)

izinli_originler = [
    origin.strip()
    for origin in os.getenv('TECHDETECT_CORS_ORIGINS', VARSAYILAN_ORIGINLER).split(',')
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=izinli_originler,
    allow_credentials=False,
    allow_methods=['GET', 'POST'],
    allow_headers=['Content-Type'],
)


class TeshisVerisi(BaseModel):
    model_config = ConfigDict(extra='forbid')

    cihaz: Literal['bilgisayar', 'telefon']
    sorun_turu: Literal[
        'siteler_acilmiyor', 'gorsel_yuklenmiyor', 'kasma',
        'baglanti_kopuyor', 'ses_yok', 'uygulama_cokuyor',
    ]
    internet_durumu: Literal['bagli', 'yavas', 'kopuk']
    siklik: Literal['surekli', 'ara_sira']
    baska_tarayicida_calisiyor: Literal['evet', 'hayir', 'denenmedi']
    diger_cihazlarda_sorun: Literal['evet', 'hayir']
    ram_kullanimi: int = Field(ge=0, le=100)


class TahminSonucu(BaseModel):
    kategori: str
    guven_gosterilebilir: bool
    guven: float | None = Field(default=None, ge=0, le=100)
    guven_uyarisi: str | None = None
    aciklama: str
    alternatifler: list[dict[str, str | float | None]]
    nedenler: list[dict[str, str]]
    oneriler: list[str]
    model_degerlendirmesi: dict[str, int | float | str] | None
    yorumlama_notu: str


def ozellik_katkilari(model, veri_df, tahmin):
    """Return additive logistic-score contributors; these are not causal effects."""
    if not hasattr(model, 'named_steps') or 'preprocessor' not in model.named_steps:
        return []
    siniflandirici = model.named_steps.get('classifier')
    if not hasattr(siniflandirici, 'coef_'):
        return []

    donusturucu = model.named_steps['preprocessor']
    kodlanmis = donusturucu.transform(veri_df)
    if hasattr(kodlanmis, 'toarray'):
        kodlanmis = kodlanmis.toarray()
    kodlanmis = np.asarray(kodlanmis)[0]
    sinif_indeksi = list(siniflandirici.classes_).index(tahmin)
    katkilar = kodlanmis * siniflandirici.coef_[sinif_indeksi]
    adlar = donusturucu.get_feature_names_out()

    alan_katkilari = {}
    for alan in GIRDI_SUTUNLARI:
        if alan == 'ram_kullanimi':
            indisler = [i for i, ad in enumerate(adlar) if ad == f'num__{alan}']
        else:
            indisler = [i for i, ad in enumerate(adlar) if ad.startswith(f'cat__{alan}_')]
        alan_katkilari[alan] = float(sum(katkilar[i] for i in indisler))

    destekleyenler = sorted(
        ((alan, katki) for alan, katki in alan_katkilari.items() if katki > 1e-9),
        key=lambda satir: satir[1], reverse=True,
    )[:3]
    sonuc = []
    for alan, _ in destekleyenler:
        deger = veri_df.iloc[0][alan]
        if alan == 'ram_kullanimi':
            yanit = f'%{int(deger)}'
        else:
            yanit = DEGER_ISIMLERI.get(str(deger), str(deger))
        sonuc.append({'alan': ALAN_ISIMLERI[alan], 'yanit': yanit})
    return sonuc


def model_degerlendirmesini_ozetle(metrics):
    if not metrics:
        return None
    secilen = next(
        (item for item in metrics.get('model_comparison', [])
         if item.get('model') == metrics.get('selected_model')),
        None,
    )
    if not secilen:
        return None
    return {
        'ornek_sayisi': int(metrics.get('rows_after_exact_deduplication', 0)),
        'yontem': '5 katlı çapraz doğrulama',
        'macro_f1': round(float(secilen.get('macro_f1', 0)), 2),
        'fold_macro_f1_sd': round(float(secilen.get('fold_macro_f1_sd', 0)), 2),
    }


@app.get('/')
def ana_sayfa():
    return {'mesaj': 'TechDetect API çalışıyor.', 'durum': 'aktif'}


@app.get('/health')
def saglik_kontrolu(request: Request):
    hazir = request.app.state.model is not None
    return {'status': 'ok' if hazir else 'degraded', 'model_hazir': hazir}


@app.post('/predict', response_model=TahminSonucu)
def tahmin_et(veri: TeshisVerisi, request: Request):
    model = request.app.state.model
    sutunlar = request.app.state.sutunlar
    if model is None or sutunlar is None:
        raise HTTPException(status_code=503, detail='Tahmin modeli şu anda kullanılamıyor.')

    try:
        girdi = pd.DataFrame([veri.model_dump()], columns=GIRDI_SUTUNLARI)
        if hasattr(model, 'named_steps') and 'preprocessor' in model.named_steps:
            model_girdisi = girdi
            tahmin = str(model.predict(model_girdisi)[0])
            siniflandirici = model.named_steps['classifier']
            siniflar = list(siniflandirici.classes_)
            olasiliklar = np.asarray(model.predict_proba(model_girdisi))[0]
            sirali_siniflar = [siniflar[i] for i in np.argsort(olasiliklar)[::-1]]
        else:
            # Backwards compatibility for the earlier one-hot-encoded tree artifact.
            model_girdisi = pd.get_dummies(girdi).reindex(columns=sutunlar, fill_value=0)
            tahmin = str(model.predict(model_girdisi)[0])
            siniflar = list(model.classes_)
            skorlar = model.predict_proba(model_girdisi)[0] if hasattr(model, 'predict_proba') else np.zeros(len(siniflar))
            olasiliklar = np.asarray(skorlar)
            sirali_siniflar = [siniflar[i] for i in np.argsort(skorlar)[::-1]]
        nedenler = ozellik_katkilari(model, girdi, tahmin)
    except Exception as hata:
        logger.exception('Tahmin üretilemedi.')
        raise HTTPException(status_code=500, detail='Tahmin oluşturulurken beklenmeyen bir hata oluştu.') from hata

    bilgi = KATEGORI_BILGISI.get(tahmin, {})
    kalibrasyon = (request.app.state.model_metrics or {}).get('confidence_evaluation', {})
    guven_gosterilebilir = bool(kalibrasyon.get('confidence_eligible', False))
    guven = round(float(olasiliklar[siniflar.index(tahmin)]) * 100, 1) if guven_gosterilebilir else None
    dusuk_esik = float((request.app.state.model_metrics or {}).get('confidence_policy', {}).get('low_confidence_threshold', 0.6))
    if not guven_gosterilebilir:
        guven_uyarisi = 'Çapraz doğrulama, kalibrasyonun güvenilir olduğunu göstermedi. Daha fazla temsilî ve etiketli örnek olmadan yüzde göstermek yanıltıcı olur.'
    elif guven is not None and guven / 100 < dusuk_esik:
        guven_uyarisi = f'Tahmin olasılığı belirlenen düşük güven eşiğinin (%{round(dusuk_esik * 100)}) altında. Sonucu kesin kabul etme.'
    else:
        guven_uyarisi = None

    alternatif_siniflar = [sinif for sinif in sirali_siniflar if sinif != tahmin][:2]
    return TahminSonucu(
        kategori=tahmin,
        guven_gosterilebilir=guven_gosterilebilir,
        guven=guven,
        guven_uyarisi=guven_uyarisi,
        aciklama=bilgi.get('aciklama', 'Model yanıtlarına göre bu kategoriyi öne çıkardı.'),
        alternatifler=[
            {
                'kategori': str(sinif),
                'olasilik': round(float(olasiliklar[siniflar.index(sinif)]) * 100, 1)
                if guven_gosterilebilir else None,
            }
            for sinif in alternatif_siniflar
        ],
        nedenler=nedenler,
        oneriler=bilgi.get('oneriler', []),
        model_degerlendirmesi=model_degerlendirmesini_ozetle(request.app.state.model_metrics),
        yorumlama_notu=(
            'Bu kategori modelin en yüksek skor aldığı tahmindir. '
            'Öne çıkan yanıtlar model skoruna katkıyı gösterir, neden-sonuç kanıtı değildir.'
        ),
    )
