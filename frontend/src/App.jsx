import { useState } from 'react'
import TeshisFormu from './components/TeshisFormu'
import './App.css'

const API_URL = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

const kategoriIsimleri = {
  DNS: 'DNS sorunu',
  Donanim: 'Donanım sorunu',
  Surucu_yazilim: 'Sürücü / yazılım sorunu',
  Tarayici: 'Tarayıcı sorunu',
  Wifi_modem: 'Wi-Fi / modem sorunu',
}

function MarkaIsareti() {
  return (
    <div className="brand-mark" aria-hidden="true">
      <svg viewBox="0 0 24 24" fill="none"><path d="M13.2 2.8 5.5 13h5.2l-.8 8.2L18.5 11h-5.4l.1-8.2Z" fill="currentColor" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" /></svg>
    </div>
  )
}

function App() {
  const [sonuc, setSonuc] = useState(null)
  const [yukleniyor, setYukleniyor] = useState(false)
  const [hata, setHata] = useState('')

  async function tahminEt(cevaplar) {
    setYukleniyor(true)
    setHata('')

    try {
      const response = await fetch(`${API_URL}/predict`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(cevaplar),
      })
      if (!response.ok) {
        const body = await response.json().catch(() => null)
        throw new Error(body?.detail || 'Tahmin isteği tamamlanamadı.')
      }
      setSonuc(await response.json())
    } catch (error) {
      console.error('TechDetect API hatası:', error)
      setHata('Sunucuya ulaşılamadı. Backend’in çalıştığını kontrol edip yeniden deneyebilirsin.')
    } finally {
      setYukleniyor(false)
    }
  }

  function bastanBasla() {
    setSonuc(null)
    setHata('')
    setYukleniyor(false)
  }

  return (
    <div className="page-shell">
      <header className="topbar">
        <a className="brand" href="#ana-icerik" aria-label="TechDetect ana sayfa">
          <MarkaIsareti /> <span>techdetect</span>
        </a>
        <div className="top-note"><span aria-hidden="true" /> Ücretsiz ön değerlendirme</div>
      </header>

      <main id="ana-icerik" className="main-layout">
        <section className="intro" aria-labelledby="sayfa-basligi">
          <div className="eyebrow">Dijital destek, daha kolay</div>
          <h1 id="sayfa-basligi">Teknik sorunlara <span>net bir başlangıç.</span></h1>
          <p className="intro-copy">Birkaç kısa soruyu yanıtla. TechDetect, yaşadığın sorunun olası kaynağını bulmana yardımcı olsun.</p>
          <div className="trust-row">
            <div className="trust-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none"><path d="m12 3 7 3v5c0 4.4-2.9 8.2-7 10-4.1-1.8-7-5.6-7-10V6l7-3Z" stroke="currentColor" strokeWidth="1.7"/><path d="m9 12 2 2 4-4" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"/></svg></div>
            <span>Yanıtların yalnızca bu değerlendirme için kullanılır.<br />Sonuçlar bilgilendirme amaçlıdır.</span>
          </div>
        </section>

        <section className="app-panel" aria-label="Teknik sorun değerlendirmesi">
          {sonuc ? (
            <div>
              <div className="status-card" role="status" aria-live="polite">
                <div className="status-icon" aria-hidden="true">✓</div>
                <span className="eyebrow">Değerlendirme tamamlandı</span>
                <span className="visually-hidden">Tahmin edilen kategori: {kategoriIsimleri[sonuc.kategori] || sonuc.kategori}</span>
              </div>
              <div className="result-category">
                <span>Modelin öne çıkardığı kategori</span>
                <h2>{kategoriIsimleri[sonuc.kategori] || sonuc.kategori}</h2>
              </div>
              {sonuc.guven_gosterilebilir ? (
                <div className="confidence-panel" role="group" aria-label="Kalibre edilmiş tahmin güveni">
                  <div className="confidence-head"><span>Kalibre edilmiş sınıf olasılığı</span><strong>%{sonuc.guven}</strong></div>
                  <div className="confidence-track" role="meter" aria-label="Tahmin olasılığı" aria-valuenow={sonuc.guven} aria-valuemin="0" aria-valuemax="100"><div className="confidence-fill" style={{ width: `${sonuc.guven}%` }} /></div>
                  <p className="result-note">Bu, doğruluk oranı değil; kalibrasyon değerlendirmesinden geçen model olasılığıdır.</p>
                </div>
              ) : (
                <div className="confidence-warning" role="status">
                  <strong>Güven yüzdesi şu an güvenilir değil</strong>
                  <span>{sonuc.guven_uyarisi}</span>
                </div>
              )}
              {sonuc.guven_gosterilebilir && sonuc.guven_uyarisi && (
                <div className="confidence-warning" role="status"><strong>Belirsiz tahmin</strong><span>{sonuc.guven_uyarisi}</span></div>
              )}
              <p className="result-description">{sonuc.aciklama}</p>
              <h3 className="result-subheading">Skoru destekleyen yanıtların</h3>
              {sonuc.nedenler?.length ? (
                <ul className="insight-list">
                  {sonuc.nedenler.map((neden) => <li key={neden.alan}><span>{neden.alan}</span><strong>{neden.yanit}</strong></li>)}
                </ul>
              ) : <p className="result-note">Model bu tahmini belirgin biçimde destekleyen tekil yanıtlar ayırt edemedi.</p>}
              <p className="result-note">Yanıt katkıları model skorunu açıklar; tek başına neden-sonuç kanıtı değildir.</p>

              {sonuc.alternatifler?.length > 0 && (
                <>
                  <h3 className="result-subheading">Diğer sıralanan kategoriler</h3>
                  <div className="alternative-list">
                    {sonuc.alternatifler.map((alternatif) => (
                      <div className={alternatif.olasilik == null ? 'alternative-item' : 'alternative-item alternative-item-probability'} key={alternatif.kategori}>
                        <span>{kategoriIsimleri[alternatif.kategori] || alternatif.kategori}</span>
                        {alternatif.olasilik != null && <strong>%{alternatif.olasilik}</strong>}
                        {alternatif.olasilik != null && <div className="confidence-track" aria-hidden="true"><div className="confidence-fill" style={{ width: `${alternatif.olasilik}%` }} /></div>}
                      </div>
                    ))}
                  </div>
                  {!sonuc.guven_gosterilebilir && <p className="result-note">Bu sıralama yalnızca model skorlarına göredir; olasılık yüzdesi değildir.</p>}
                </>
              )}

              {sonuc.oneriler?.length > 0 && (
                <>
                  <h3 className="result-subheading">Deneyebileceğin sonraki adımlar</h3>
                  <ol className="recommendation-list">
                    {sonuc.oneriler.map((oneri) => <li key={oneri}>{oneri}</li>)}
                  </ol>
                </>
              )}

              {sonuc.model_degerlendirmesi && (
                <div className="model-quality">
                  <strong>Modelin genel değerlendirmesi</strong>
                  <span>{sonuc.model_degerlendirmesi.ornek_sayisi} kayıt üzerinde {sonuc.model_degerlendirmesi.yontem}; macro F1 {Number(sonuc.model_degerlendirmesi.macro_f1).toFixed(2)} (katlar arası sapma {Number(sonuc.model_degerlendirmesi.fold_macro_f1_sd).toFixed(2)}).</span>
                  <small>Bu toplu ölçüm, bu tahminin doğru olma olasılığını göstermez.</small>
                </div>
              )}
              <p className="disclaimer">{sonuc.yorumlama_notu} Veri kümesi küçük olduğundan sonucu kesin teşhis olarak değerlendirme.</p>
              <button className="primary-button" type="button" onClick={bastanBasla}>Yeni değerlendirme başlat <span aria-hidden="true">→</span></button>
            </div>
          ) : (
            <>
              {hata && <div className="error-box" role="alert">{hata}</div>}
              <TeshisFormu onBitti={tahminEt} yukleniyor={yukleniyor} />
            </>
          )}
        </section>
      </main>

      <footer className="page-footer">TechDetect · Teknik sorunları anlamak için daha kolay bir ilk adım.</footer>
    </div>
  )
}

export default App
