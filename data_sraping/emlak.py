
import csv
import time
import os
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

SU_ANKI_KLASOR = os.path.dirname(os.path.abspath(__file__))
CSV_FILE_PATH = os.path.join(
    SU_ANKI_KLASOR,
    "ankara_emlak_FINAL_FULL_KONUM_3.csv"
)


def save_to_csv(data_list):
    fields = [
        'ilan_no', 'kategori', 'fiyat', 'oda_sayisi', 'm2',
        'bulundugu_kat', 'bina_yasi', 'isinma_tipi', 'tapu_durumu',
        'banyo_sayisi', 'kat_sayisi', 'krediye_uygun', 'esya_durumu',
        'firma_adi', 'ilan_tarihi', 'ilce', 'mahalle', 'url'
    ]

    file_exists = os.path.isfile(CSV_FILE_PATH)

    with open(
        CSV_FILE_PATH,
        mode='a',
        newline='',
        encoding='utf-8-sig'
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fields,
            delimiter=';'
        )

        if not file_exists:
            writer.writeheader()

        writer.writerows(data_list)
        file.flush()


def parse_detay_tablosu(soup):
    """
    Detay sayfasındaki table > tr satırlarını
    {etiket: deger} sözlüğüne çevirir.
    """

    tablo = {}

    for row in soup.select('table tr'):
        cells = row.find_all(['td', 'th'])

        if len(cells) >= 2:
            key = cells[0].get_text(strip=True)
            val = cells[1].get_text(strip=True)

            if key:
                tablo[key] = val

    return tablo


def get_detay_verileri(context, url):

    result = {
        'kat_sayisi': '-',
        'ilan_tarihi': '-',
        'ilce': '-',
        'mahalle': '-',
        'ilan_no_detay': '-'
    }

    new_page = None

    try:
        new_page = context.new_page()

        new_page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        try:
            new_page.wait_for_selector('table', timeout=6000)
        except Exception:
            pass

        time.sleep(8)

        soup = BeautifulSoup(
            new_page.content(),
            'html.parser'
        )

        tablo = parse_detay_tablosu(soup)

        # İLAN NUMARASI
        result['ilan_no_detay'] = tablo.get('İlan no', '-')

        # KAT SAYISI
        result['kat_sayisi'] = tablo.get(
            'Kat Sayısı',
            tablo.get('Toplam Kat', '-')
        )

        # İLAN TARİHİ
        time_tag = soup.find(
            'time',
            attrs={'datetime': True}
        )

        if time_tag:
            result['ilan_tarihi'] = time_tag['datetime']
        else:
            result['ilan_tarihi'] = tablo.get(
                'Son Güncelleme',
                tablo.get('İlan Tarihi', '-')
            )

        # KONUM
        addr = soup.select_one('.detail-info-location')

        if addr:
            parts = [
                d.get_text(strip=True)
                for d in addr.find_all('div')
                if d.get_text(strip=True)
            ]

            if len(parts) >= 2:
                result['ilce'] = parts[1]

            if len(parts) >= 3:
                result['mahalle'] = parts[2]

    except Exception as e:
        print(f"    [Detay Hatası] {e}")

    finally:
        if new_page:
            new_page.close()

    return result


def main():

    with sync_playwright() as p:

        try:
            browser = p.chromium.connect_over_cdp(
                "http://localhost:9222"
            )

            context = browser.contexts[0]
            page = context.pages[0]

            print(
                f"Bağlantı kuruldu. Çıktı: {CSV_FILE_PATH}"
            )

        except Exception as e:
            print(f"HATA: Chrome bağlantısı kurulamadı! {e}")
            return

        # HEPSİEMLAK ANKARA KİRALIK İLANLARI
        for page_num in range(13, 300):

            target_url = (
                f"https://www.xxxxxxxxxxx.com/"
                f"ankara-kiralik?page={page_num}"
            )

            kategori = "Kiralık"

            print(
                f"\n>>> Sayfa {page_num} işleniyor... "
                f"[{kategori}]"
            )

            try:
                page.goto(
                    target_url,
                    wait_until="domcontentloaded",
                    timeout=60000
                )

                time.sleep(5)

                page.evaluate(
                    "window.scrollTo(0, document.body.scrollHeight)"
                )

                time.sleep(5)

                soup = BeautifulSoup(
                    page.content(),
                    'html.parser'
                )

                listings = soup.select('.listing-item')

                print(
                    f"    Bu sayfada {len(listings)} ilan bulundu."
                )

                final_data = []

                for index, listing in enumerate(listings):

                    try:

                        # İLAN URL
                        link = listing.select_one(
                            'a.listingView__card-link'
                        )

                        if link and link.get('href'):
                            href = link['href']

                            url = (
                                href
                                if href.startswith('http')
                                else "https://www.xxxxxxxxxxx.com" + href
                            )
                        else:
                            url = "-"

                        # İLAN NUMARASI
                        article = listing.find('article')

                        ilan_no = (
                            article.get('id', '-')
                            if article else "-"
                        )

                        # FİYAT
                        fiyat_el = listing.select_one(
                            '.list-view-price'
                        )

                        fiyat = (
                            fiyat_el.get_text(strip=True)
                            .replace("TL", "")
                            .replace(".", "")
                            .strip()
                            if fiyat_el else "0"
                        )

                        # ODA SAYISI
                        oda_el = listing.select_one(
                            '.houseRoomCount'
                        )

                        oda = (
                            oda_el.get_text(strip=True)
                            .replace("\n", "")
                            .strip()
                            if oda_el else "-"
                        )

                        # METREKARE
                        m2_el = listing.select_one(
                            '.squareMeter'
                        )

                        m2 = (
                            m2_el.get_text(strip=True)
                            .replace("m²", "")
                            .strip()
                            if m2_el else "-"
                        )

                        # BİNA YAŞI
                        yas_el = listing.select_one(
                            '.buildingAge'
                        )

                        yas = (
                            yas_el.get_text(strip=True)
                            .replace(" Yaşında", "")
                            .strip()
                            if yas_el else "-"
                        )

                        # BULUNDUĞU KAT
                        kat_el = listing.select_one(
                            '.floortype'
                        )

                        bulundugu_kat = (
                            kat_el.get_text(strip=True)
                            if kat_el else "-"
                        )

                        # FİRMA ADI
                        firma_el = listing.select_one(
                            '.listing-card--owner-info__firm-name'
                        )

                        firma = (
                            firma_el.get_text(strip=True)
                            if firma_el else "-"
                        )

                        # LİSTE SAYFASINDAN KONUM
                        adres_el = listing.select_one('address')

                        konum_liste = (
                            adres_el.get_text(strip=True)
                            if adres_el else "-"
                        )

                        konum_parts = [
                            part.strip()
                            for part in konum_liste.replace(
                                ' / ', '/'
                            ).split('/')
                            if part.strip()
                        ]

                        ilce_yedek = (
                            konum_parts[1]
                            if len(konum_parts) >= 2
                            else (
                                konum_parts[0]
                                if konum_parts else "-"
                            )
                        )

                        mahalle_yedek = (
                            konum_parts[2]
                            if len(konum_parts) >= 3
                            else "-"
                        )

                        # DETAY SAYFASINDAN VERİ ÇEK
                        detay = {
                            'kat_sayisi': '-',
                            'ilan_tarihi': '-',
                            'ilce': '-',
                            'mahalle': '-',
                            'ilan_no_detay': '-'
                        }

                        if url != "-":
                            detay = get_detay_verileri(
                                context,
                                url
                            )

                        # DETAYDAN İLAN NUMARASI YEDEĞİ
                        if (
                            ilan_no == "-"
                            and detay['ilan_no_detay'] != "-"
                        ):
                            ilan_no = detay['ilan_no_detay']

                        # DETAYDAN GELEN KONUMU ÖNCELİKLİ KULLAN
                        final_ilce = (
                            detay['ilce']
                            if detay['ilce'] != '-'
                            else ilce_yedek
                        )

                        final_mahalle = (
                            detay['mahalle']
                            if detay['mahalle'] != '-'
                            else mahalle_yedek
                        )

                        print(
                            f"    [{index + 1}/{len(listings)}] "
                            f"{ilan_no} | "
                            f"Kat: {detay['kat_sayisi']} | "
                            f"Tarih: {detay['ilan_tarihi']} | "
                            f"{final_ilce} / {final_mahalle}"
                        )

                        # CSV VERİLERİ
                        final_data.append({
                            'ilan_no': ilan_no,
                            'kategori': kategori,
                            'fiyat': fiyat,
                            'oda_sayisi': oda,
                            'm2': m2,
                            'bulundugu_kat': bulundugu_kat,
                            'bina_yasi': yas,
                            'isinma_tipi': "Kombi (Doğalgaz)",
                            'tapu_durumu': "Kat Mülkiyeti",
                            'banyo_sayisi': "1",
                            'kat_sayisi': detay['kat_sayisi'],
                            'krediye_uygun': "Evet",
                            'esya_durumu': "Boş",
                            'firma_adi': firma,
                            'ilan_tarihi': detay['ilan_tarihi'],
                            'ilce': final_ilce,
                            'mahalle': final_mahalle,
                            'url': url
                        })

                        time.sleep(3)

                    except Exception as inner_e:
                        print(
                            f"    İlan işleme hatası: {inner_e}"
                        )
                        continue

                # CSV DOSYASINA KAYDET
                if final_data:
                    save_to_csv(final_data)

                    print(
                        f"Sayfa {page_num}: "
                        f"{len(final_data)} ilan diske yazıldı."
                    )

            except Exception as e:
                print(f"Sayfa hatası: {e}")
                continue

        print(
            f"\nİşlem Tamamlandı. Dosya: {CSV_FILE_PATH}"
        )


if __name__ == "__main__":
    main()
