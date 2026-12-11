import { useEffect, useRef, useState } from 'react'
import { sorular } from '../data/sorular'

function TeshisFormu({ onBitti, yukleniyor }) {
  const [adim, setAdim] = useState(0)
  const [cevaplar, setCevaplar] = useState({})
  const [ram, setRam] = useState(50)
  const soruBasligiRef = useRef(null)
  const oncekiAdimRef = useRef(adim)
  const toplamAdim = sorular.length + 1
  const ramAdimi = adim === sorular.length
  const soru = sorular[adim]
  const ilerleme = Math.round(((adim + 1) / toplamAdim) * 100)

  useEffect(() => {
    if (oncekiAdimRef.current !== adim) {
      soruBasligiRef.current?.focus()
      oncekiAdimRef.current = adim
    }
  }, [adim])

  function sec(deger) {
    const alanlar = sorular.map(({ alan }) => alan)
    setCevaplar((onceki) => {
      const temiz = { ...onceki, [soru.alan]: deger }
      for (const alan of alanlar.slice(adim + 1)) delete temiz[alan]
      return temiz
    })
    setAdim((onceki) => onceki + 1)
  }

  function geri() {
    if (adim > 0 && !yukleniyor) setAdim((onceki) => onceki - 1)
  }

  function bitir(event) {
    event.preventDefault()
    onBitti({ ...cevaplar, ram_kullanimi: ram })
  }

  return (
    <form onSubmit={bitir} aria-busy={yukleniyor}>
      <div className="progress-head"><strong>Ön değerlendirme</strong><span>{adim + 1} / {toplamAdim}</span></div>
      <div className="progress-track" role="progressbar" aria-label="Form ilerlemesi" aria-valuenow={ilerleme} aria-valuemin="0" aria-valuemax="100" aria-valuetext={`Adım ${adim + 1} / ${toplamAdim}`}><div className="progress-fill" style={{ width: `${ilerleme}%` }} /></div>

      {!ramAdimi ? (
        <fieldset className="question-fieldset" disabled={yukleniyor}>
          <legend ref={soruBasligiRef} className="question-legend" tabIndex={-1} aria-describedby="soru-ipucu">
            <span className="question-group">{soru.grup}</span>
            <span className="question-title">{soru.soru}</span>
          </legend>
          <span id="soru-ipucu" className="question-kicker">{soru.ipucu}</span>
          <div className="option-list">
            {soru.secenekler.map((secenek) => {
              const secili = cevaplar[soru.alan] === secenek.deger
              return (
                <button className="option-button" type="button" key={secenek.deger} aria-pressed={secili} onClick={() => sec(secenek.deger)}>
                  <span className="option-dot" aria-hidden="true" />
                  <span className="option-copy"><span className="option-label">{secenek.etiket}</span>{secenek.aciklama && <span className="option-description">{secenek.aciklama}</span>}</span>
                  <span className="option-arrow" aria-hidden="true">→</span>
                </button>
              )
            })}
          </div>
        </fieldset>
      ) : (
        <>
          <span className="question-group">Cihaz durumu</span>
          <label ref={soruBasligiRef} className="question-title" htmlFor="ram-kullanim" tabIndex={-1}>Cihazındaki bellek kullanımı yaklaşık ne kadar?</label>
          <p id="ram-yardim" className="ram-hint">Bilgisayarda Görev Yöneticisi → Performans → Bellek bölümünden bakabilirsin. Telefon kullanıyorsan ya da bilmiyorsan yaklaşık değerde bırakabilirsin.</p>
          <input id="ram-kullanim" className="range-input" type="range" min="0" max="100" step="1" value={ram} disabled={yukleniyor} onChange={(event) => setRam(Number(event.target.value))} aria-valuetext={`Yüzde ${ram}`} aria-describedby="ram-yardim" />
          <div className="ram-value">%{ram} <small>kullanım</small></div>
          <button className="primary-button" type="submit" disabled={yukleniyor}>
            {yukleniyor ? <><span className="spinner spinner-inline" aria-hidden="true" /> Analiz ediliyor</> : <>Olası nedeni bul <span aria-hidden="true">→</span></>}
          </button>
        </>
      )}

      <div className="form-footer">
        {adim > 0 ? <button className="text-button" type="button" onClick={geri} disabled={yukleniyor}><span aria-hidden="true">←</span> Önceki adım</button> : <span />}
        <span className="helper-copy">Yaklaşık 1 dakika sürer</span>
      </div>
      {yukleniyor && <div className="visually-hidden" role="status" aria-live="polite">Yanıtların analiz ediliyor.</div>}
    </form>
  )
}

export default TeshisFormu
