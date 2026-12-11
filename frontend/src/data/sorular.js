// This bank uses only feature names and values represented in the training data.
export const sorular = [
  {
    alan: 'cihaz',
    grup: 'Cihaz ve belirti',
    soru: 'Sorun hangi cihazda yaşanıyor?',
    ipucu: 'Sorunu fark ettiğin cihazı seç.',
    secenekler: [
      { deger: 'bilgisayar', etiket: 'Bilgisayar', aciklama: 'Masaüstü bilgisayar veya dizüstü' },
      { deger: 'telefon', etiket: 'Telefon', aciklama: 'Akıllı telefon' },
    ],
  },
  {
    alan: 'sorun_turu',
    grup: 'Cihaz ve belirti',
    soru: 'Yaşadığın sorunu en iyi hangisi anlatıyor?',
    ipucu: 'Olası nedeni değil, fark ettiğin ana belirtiyi seç.',
    secenekler: [
      { deger: 'siteler_acilmiyor', etiket: 'Siteler açılmıyor', aciklama: 'Sayfa yüklenmiyor veya siteye ulaşılamıyor' },
      { deger: 'gorsel_yuklenmiyor', etiket: 'Görseller yüklenmiyor', aciklama: 'Sayfa açılıyor ama resimler görünmüyor' },
      { deger: 'kasma', etiket: 'Cihaz yavaşlıyor veya donuyor', aciklama: 'Uygulamalar geç tepki veriyor ya da takılıyor' },
      { deger: 'baglanti_kopuyor', etiket: 'Bağlantı sık sık kesiliyor', aciklama: 'Wi-Fi veya internet bağlantısı kopuyor' },
      { deger: 'ses_yok', etiket: 'Ses gelmiyor', aciklama: 'Ses çıkışı yok ya da kesintili' },
      { deger: 'uygulama_cokuyor', etiket: 'Uygulama beklenmedik şekilde kapanıyor', aciklama: 'Uygulama kendi kendine kapanıyor' },
    ],
  },
  {
    alan: 'internet_durumu',
    grup: 'Bağlantı ve tekrar',
    soru: 'Sorun yaşanırken internet bağlantın nasıl?',
    ipucu: 'Yalnızca sorun anındaki bağlantı durumunu düşün.',
    secenekler: [
      { deger: 'bagli', etiket: 'Bağlı ve normal', aciklama: 'Diğer işlemler olağan hızda çalışıyor' },
      { deger: 'yavas', etiket: 'Bağlı ama yavaş', aciklama: 'Sayfalar veya içerikler geç yükleniyor' },
      { deger: 'kopuk', etiket: 'Bağlantı yok veya kopuk', aciklama: 'İnternet erişimi sağlanamıyor ya da sık kesiliyor' },
    ],
  },
  {
    alan: 'siklik',
    grup: 'Bağlantı ve tekrar',
    soru: 'Bu sorun ne sıklıkla tekrarlanıyor?',
    ipucu: 'Sorunun genel seyrine göre yanıtla.',
    secenekler: [
      { deger: 'surekli', etiket: 'Sürekli veya çoğu kullanımda', aciklama: 'Sorun neredeyse her seferinde ortaya çıkıyor' },
      { deger: 'ara_sira', etiket: 'Ara sıra', aciklama: 'Sorun zaman zaman ortaya çıkıyor' },
    ],
  },
  {
    alan: 'baska_tarayicida_calisiyor',
    grup: 'Karşılaştırma',
    soru: 'Aynı site veya işlem başka bir tarayıcıda çalışıyor mu?',
    ipucu: 'Web siteleri ve web içerikleri için yararlı. Sorun tarayıcıyla ilgili değilse “Denemedim / uygun değil” seçebilirsin.',
    secenekler: [
      { deger: 'evet', etiket: 'Evet, başka tarayıcıda çalışıyor' },
      { deger: 'hayir', etiket: 'Hayır, orada da çalışmıyor' },
      { deger: 'denenmedi', etiket: 'Denemedim / uygun değil' },
    ],
  },
  {
    alan: 'diger_cihazlarda_sorun',
    grup: 'Karşılaştırma',
    soru: 'Aynı ağdaki başka cihazlarda da benzer sorun var mı?',
    ipucu: 'Bu yanıt sorunun tek cihazla mı, ağdaki birden fazla cihazla mı sınırlı olduğunu karşılaştırır.',
    secenekler: [
      { deger: 'evet', etiket: 'Evet, başka cihazlarda da var' },
      { deger: 'hayir', etiket: 'Hayır, yalnızca bu cihazda var' },
    ],
  },
]
