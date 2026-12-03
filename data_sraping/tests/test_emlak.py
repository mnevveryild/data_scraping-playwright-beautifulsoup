
from bs4 import BeautifulSoup

from data_sraping.emlak import parse_detay_tablosu


def test_parse_detay_tablosu():
    html = """
    <table>
        <tr>
            <td>İlan no</td>
            <td>12345</td>
        </tr>
        <tr>
            <td>Kat Sayısı</td>
            <td>4</td>
        </tr>
    </table>
    """

    soup = BeautifulSoup(html, "html.parser")

    result = parse_detay_tablosu(soup)

    assert result["İlan no"] == "12345"
    assert result["Kat Sayısı"] == "4"


def test_parse_detay_tablosu_bos():
    html = "<html><body></body></html>"

    soup = BeautifulSoup(html, "html.parser")

    result = parse_detay_tablosu(soup)

    assert result == {}
