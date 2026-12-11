"""Validate the triage data, compare classifiers, and save the best pipeline."""

import json
from pathlib import Path
from statistics import mean, stdev

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.base import clone
from sklearn.ensemble import ExtraTreesClassifier, GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier


KLASOR = Path(__file__).resolve().parent
VERI_YOLU = KLASOR / 'datasets' / 'sorun_verisi.csv'
HEDEF = 'sorun_kategorisi'
KATEGORIK = [
    'cihaz', 'sorun_turu', 'internet_durumu', 'siklik',
    'baska_tarayicida_calisiyor', 'diger_cihazlarda_sorun',
]
SAYISAL = ['ram_kullanimi']
GEREKLI_SUTUNLAR = KATEGORIK + SAYISAL + [HEDEF]
SINIFLAR = {'DNS', 'Donanim', 'Surucu_yazilim', 'Tarayici', 'Wifi_modem'}
KATEGORI_DEGERLERI = {
    'cihaz': {'bilgisayar', 'telefon'},
    'sorun_turu': {
        'siteler_acilmiyor', 'gorsel_yuklenmiyor', 'kasma',
        'baglanti_kopuyor', 'ses_yok', 'uygulama_cokuyor',
    },
    'internet_durumu': {'bagli', 'yavas', 'kopuk'},
    'siklik': {'surekli', 'ara_sira'},
    'baska_tarayicida_calisiyor': {'evet', 'hayir', 'denenmedi'},
    'diger_cihazlarda_sorun': {'evet', 'hayir'},
}
BROWSER_RELATED_ISSUES = {'siteler_acilmiyor', 'gorsel_yuklenmiyor'}
CONFIDENCE_POLICY = {
    'minimum_validation_samples': 200,
    'minimum_brier_relative_improvement': 0.05,
    'require_log_loss_improvement': True,
    'maximum_top_label_ece': 0.10,
    'low_confidence_threshold': 0.60,
    'reliability_bins': 5,
}


def pipeline(algoritma):
    donusturucu = ColumnTransformer(
        transformers=[
            ('cat', OneHotEncoder(handle_unknown='ignore'), KATEGORIK),
            ('num', StandardScaler(), SAYISAL),
        ],
        remainder='drop',
    )
    return Pipeline([('preprocessor', donusturucu), ('classifier', algoritma)])


def veri_kontrol_et():
    if not VERI_YOLU.is_file():
        raise FileNotFoundError(f'Eğitim verisi bulunamadı: {VERI_YOLU}')

    df = pd.read_csv(VERI_YOLU)
    eksik = set(GEREKLI_SUTUNLAR) - set(df.columns)
    fazladan = set(df.columns) - set(GEREKLI_SUTUNLAR)
    if eksik or fazladan:
        raise ValueError(f'Sütun şeması uyumsuz. Eksik: {sorted(eksik)}; fazla: {sorted(fazladan)}')
    if df.empty:
        raise ValueError('Eğitim verisi boş.')

    for sutun in KATEGORIK + [HEDEF]:
        df[sutun] = df[sutun].astype('string').str.strip()
    df[SAYISAL[0]] = pd.to_numeric(df[SAYISAL[0]], errors='coerce')
    if df.isna().any().any():
        raise ValueError(f'Boş veya geçersiz değer var: {df.isna().sum().loc[lambda s: s.gt(0)].to_dict()}')

    for sutun, izinli in KATEGORI_DEGERLERI.items():
        bulunan = set(df[sutun].unique())
        if bulunan - izinli:
            raise ValueError(f'{sutun} alanında bilinmeyen değerler var: {sorted(bulunan - izinli)}')
    if not df[SAYISAL[0]].between(0, 100).all():
        raise ValueError('ram_kullanimi 0 ile 100 arasında olmalı.')
    if set(df[HEDEF].unique()) != SINIFLAR:
        raise ValueError(f'Hedef etiketleri beklenen beş sınıfla eşleşmiyor: {sorted(df[HEDEF].unique())}')

    feature_duplicate = df.duplicated(KATEGORIK + SAYISAL, keep=False)
    conflicting = df.loc[feature_duplicate].groupby(KATEGORIK + SAYISAL, dropna=False)[HEDEF].nunique()
    if conflicting.gt(1).any():
        raise ValueError('Aynı girdi özellikleri farklı hedef sınıflara atanmış; veriyi elle inceleyin.')

    baslangic_satiri = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    return df, baslangic_satiri - len(df)


def olasilik_raporu(y_true, probs, labels):
    indeks = {etiket: i for i, etiket in enumerate(labels)}
    gercek = np.array([indeks[etiket] for etiket in y_true])
    one_hot = np.eye(len(labels))[gercek]
    tahmin_indeksleri = np.argmax(probs, axis=1)
    tahminler = np.array(labels)[tahmin_indeksleri]
    tepe_guven = np.max(probs, axis=1)
    dogru = (tahminler == np.asarray(y_true))
    bins = np.linspace(0.0, 1.0, CONFIDENCE_POLICY['reliability_bins'] + 1)

    def curve(skorlar, hedefler):
        points = []
        for alt, ust in zip(bins[:-1], bins[1:]):
            secili = (skorlar >= alt) & ((skorlar < ust) if ust < 1 else (skorlar <= ust))
            if secili.any():
                points.append({
                    'mean_predicted': float(np.mean(skorlar[secili])),
                    'observed_frequency': float(np.mean(hedefler[secili])),
                    'count': int(np.sum(secili)),
                })
        return points

    top_curve = curve(tepe_guven, dogru.astype(float))
    top_ece = sum(
        point['count'] / len(y_true)
        * abs(point['mean_predicted'] - point['observed_frequency'])
        for point in top_curve
    )
    per_class_curve = {
        label: curve(probs[:, i], one_hot[:, i])
        for i, label in enumerate(labels)
    }
    return {
        'accuracy': float(accuracy_score(y_true, tahminler)),
        'macro_f1': float(f1_score(y_true, tahminler, average='macro', zero_division=0)),
        'multiclass_brier_score': float(np.mean(np.sum((probs - one_hot) ** 2, axis=1))),
        'log_loss': float(log_loss(y_true, probs, labels=labels)),
        'top_label_ece': float(top_ece),
        'top_label_calibration_curve': top_curve,
        'per_class_calibration_curves': per_class_curve,
    }


def capraz_dogrulanmis_olasiliklar(X, y, algoritma, method, labels, katlamali):
    probs = np.full((len(X), len(labels)), np.nan)
    for egitim_indisleri, test_indisleri in katlamali.split(X, y):
        base = pipeline(clone(algoritma))
        if method == 'raw':
            fold_model = base
        else:
            # Each outer test fold stays entirely outside calibration and model fitting.
            fold_model = CalibratedClassifierCV(estimator=base, method=method, cv=3)
        fold_model.fit(X.iloc[egitim_indisleri], y.iloc[egitim_indisleri])
        fold_probs = fold_model.predict_proba(X.iloc[test_indisleri])
        fold_classes = list(fold_model.classes_)
        for column, label in enumerate(labels):
            probs[test_indisleri, column] = fold_probs[:, fold_classes.index(label)]
    if np.isnan(probs).any():
        raise RuntimeError('Çapraz doğrulanmış olasılıkların bir bölümü üretilemedi.')
    return olasilik_raporu(y.to_numpy(), probs, labels)


def main():
    df, silinen_tekrar = veri_kontrol_et()
    X = df[KATEGORIK + SAYISAL]
    y = df[HEDEF]
    if y.value_counts().min() < 5:
        raise ValueError('5 katlı stratified değerlendirme için her sınıfta en az 5 örnek gerekli.')

    adaylar = {
        'DecisionTreeClassifier': DecisionTreeClassifier(max_depth=4, random_state=42),
        'RandomForestClassifier': RandomForestClassifier(
            n_estimators=300, min_samples_leaf=2, class_weight='balanced',
            random_state=42, n_jobs=1,
        ),
        'ExtraTreesClassifier': ExtraTreesClassifier(
            n_estimators=300, min_samples_leaf=2, class_weight='balanced',
            random_state=42, n_jobs=1,
        ),
        'GradientBoostingClassifier': GradientBoostingClassifier(
            n_estimators=100, max_depth=2, learning_rate=0.05, random_state=42,
        ),
        'LogisticRegression': LogisticRegression(
            max_iter=2000, class_weight='balanced', C=0.3,
        ),
    }
    katlamali = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    confusion_labels = sorted(SINIFLAR)
    raporlar = []

    for ad, algoritma in adaylar.items():
        tahminler = pd.Series(index=X.index, dtype='object')
        fold_f1 = []
        fold_accuracy = []
        for egitim_indisleri, test_indisleri in katlamali.split(X, y):
            fold_model = clone(pipeline(algoritma))
            fold_model.fit(X.iloc[egitim_indisleri], y.iloc[egitim_indisleri])
            fold_tahminleri = fold_model.predict(X.iloc[test_indisleri])
            tahminler.iloc[test_indisleri] = fold_tahminleri
            fold_f1.append(float(f1_score(y.iloc[test_indisleri], fold_tahminleri, average='macro', zero_division=0)))
            fold_accuracy.append(float(accuracy_score(y.iloc[test_indisleri], fold_tahminleri)))
        tahminler = tahminler.loc[X.index].to_numpy()
        rapor = {
            'model': ad,
            'accuracy': float(accuracy_score(y, tahminler)),
            'macro_precision': float(precision_score(y, tahminler, average='macro', zero_division=0)),
            'macro_recall': float(recall_score(y, tahminler, average='macro', zero_division=0)),
            'macro_f1': float(f1_score(y, tahminler, average='macro', zero_division=0)),
            'fold_macro_f1': fold_f1,
            'fold_macro_f1_mean': float(mean(fold_f1)),
            'fold_macro_f1_sd': float(stdev(fold_f1)),
            'fold_accuracy_mean': float(mean(fold_accuracy)),
            'fold_accuracy_sd': float(stdev(fold_accuracy)),
            'weighted_f1': float(f1_score(y, tahminler, average='weighted', zero_division=0)),
            'labels': confusion_labels,
            'confusion_matrix': confusion_matrix(y, tahminler, labels=confusion_labels).tolist(),
            'per_class': classification_report(
                y, tahminler, labels=confusion_labels, output_dict=True, zero_division=0,
            ),
        }
        raporlar.append(rapor)
        print(
            f"{ad}: accuracy={rapor['accuracy']:.3f}, "
            f"macro_precision={rapor['macro_precision']:.3f}, "
            f"macro_recall={rapor['macro_recall']:.3f}, macro_f1={rapor['macro_f1']:.3f}"
        )
        print(f"  fold macro F1: {rapor['fold_macro_f1_mean']:.3f} +/- {rapor['fold_macro_f1_sd']:.3f}")
        print('  confusion matrix (labels:', ', '.join(confusion_labels), ')')
        for satir in rapor['confusion_matrix']:
            print(' ', satir)

    # Macro F1 is used because each diagnostic class matters and the data is small.
    secilen = max(raporlar, key=lambda rapor: (rapor['macro_f1'], rapor['accuracy']))
    secilen_algoritma = adaylar[secilen['model']]

    # Evaluate a relevance-based browser-question skip without adding an input feature.
    uyarlanan_X = X.copy()
    tarayici_sorunu = uyarlanan_X['sorun_turu'].isin(BROWSER_RELATED_ISSUES)
    uyarlanan_X.loc[~tarayici_sorunu, 'baska_tarayicida_calisiyor'] = 'denenmedi'
    uyarlanan_tahmin = pd.Series(index=uyarlanan_X.index, dtype='object')
    for egitim_indisleri, test_indisleri in katlamali.split(uyarlanan_X, y):
        fold_model = clone(pipeline(secilen_algoritma))
        fold_model.fit(uyarlanan_X.iloc[egitim_indisleri], y.iloc[egitim_indisleri])
        uyarlanan_tahmin.iloc[test_indisleri] = fold_model.predict(uyarlanan_X.iloc[test_indisleri])
    uyarlanan_macro_f1 = float(f1_score(y, uyarlanan_tahmin, average='macro', zero_division=0))
    soru_deneyi = {
        'change_tested': 'Skip the existing other-browser question for non-browser symptoms and use its existing "denenmedi" value.',
        'new_model_features': 0,
        'baseline_macro_f1': secilen['macro_f1'],
        'conditional_macro_f1': uyarlanan_macro_f1,
        'delta_macro_f1': uyarlanan_macro_f1 - secilen['macro_f1'],
        'adopted': uyarlanan_macro_f1 >= secilen['macro_f1'],
        'note': 'The conditional version is not used when its cross-validated class differentiation is lower.',
    }
    print(f"Browser follow-up conditional test macro F1: {uyarlanan_macro_f1:.3f} (baseline {secilen['macro_f1']:.3f})")

    kalibrasyon_raporlari = {}
    for method in ['raw', 'sigmoid', 'isotonic']:
        kalibrasyon_raporlari[method] = capraz_dogrulanmis_olasiliklar(
            X, y, secilen_algoritma, method, confusion_labels, katlamali,
        )
    ham = kalibrasyon_raporlari['raw']
    uygun_yontemler = []
    for method in ['sigmoid', 'isotonic']:
        result = kalibrasyon_raporlari[method]
        brier_gain = (ham['multiclass_brier_score'] - result['multiclass_brier_score']) / ham['multiclass_brier_score']
        result['brier_relative_improvement'] = float(brier_gain)
        if (
            len(df) >= CONFIDENCE_POLICY['minimum_validation_samples']
            and brier_gain >= CONFIDENCE_POLICY['minimum_brier_relative_improvement']
            and result['log_loss'] < ham['log_loss']
            and result['top_label_ece'] <= CONFIDENCE_POLICY['maximum_top_label_ece']
        ):
            uygun_yontemler.append(method)

    secilen_kalibrasyon = min(
        uygun_yontemler,
        key=lambda method: kalibrasyon_raporlari[method]['log_loss'],
        default=None,
    )
    guven_gosterilebilir = secilen_kalibrasyon is not None
    guven_raporu = {
        'evaluation': 'nested cross-validation: 5 stratified outer folds; calibration fit only within each outer training fold using 3 inner folds',
        'validation_samples': len(df),
        'confidence_eligible': guven_gosterilebilir,
        'selected_calibration': secilen_kalibrasyon,
        'policy': CONFIDENCE_POLICY,
        'methods': kalibrasyon_raporlari,
        'note': 'ECE is top-label expected calibration error; class-wise reliability curves use five probability bins. Calibration estimates are uncertain on a small dataset.',
    }
    print(
        'Probability check: '
        f"raw Brier={ham['multiclass_brier_score']:.4f}, LogLoss={ham['log_loss']:.4f}, top-ECE={ham['top_label_ece']:.4f}; "
        f"confidence display eligible={guven_gosterilebilir}"
    )

    if secilen_kalibrasyon:
        nihai_model = CalibratedClassifierCV(
            estimator=pipeline(clone(secilen_algoritma)),
            method=secilen_kalibrasyon,
            cv=5,
        )
    else:
        nihai_model = pipeline(clone(secilen_algoritma))
    nihai_model.fit(X, y)

    rapor_dosyasi = {
        'dataset': 'datasets/sorun_verisi.csv',
        'evaluation': '5-fold stratified out-of-fold predictions; preprocessing fit inside each fold',
        'random_state': 42,
        'rows_before_exact_deduplication': len(df) + silinen_tekrar,
        'rows_after_exact_deduplication': len(df),
        'exact_duplicates_removed': silinen_tekrar,
        'class_counts': {str(k): int(v) for k, v in y.value_counts().sort_index().items()},
        'selected_model': secilen['model'],
        'selection_metric': 'macro_f1, then accuracy as tie-breaker',
        'model_comparison': raporlar,
        'questionnaire_experiment': soru_deneyi,
        'confidence_policy': CONFIDENCE_POLICY,
        'confidence_evaluation': guven_raporu,
    }
    (KLASOR / 'model_metrics.json').write_text(
        json.dumps(rapor_dosyasi, ensure_ascii=False, indent=2) + '\n', encoding='utf-8',
    )
    joblib.dump(nihai_model, KLASOR / 'model.joblib')
    # Keep the companion artifact path and interface; this is now the raw input schema.
    joblib.dump(KATEGORIK + SAYISAL, KLASOR / 'sutunlar.joblib')
    print(f"Seçilen model: {secilen['model']} (5-kat macro F1={secilen['macro_f1']:.3f})")
    print(f"Model tüm {len(df)} temiz kayıtla yeniden eğitildi.")


if __name__ == '__main__':
    main()
