"""Writes the invented accounting files in fixtures/files/ with openpyxl, python-docx, reportlab and LibreOffice.

    python make_files.py      # needs openpyxl, python-docx, reportlab and soffice; the results are committed

serre-ar.pdf is ajour-ar.xlsx printed by LibreOffice before its columns were widened: the texts run into each other.

Nobody in these files exists. Every name, number and address is made up.
"""
import datetime as dt
import subprocess
import tempfile
from pathlib import Path

import docx
import openpyxl
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from openpyxl.comments import Comment
from openpyxl.drawing.image import Image
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

OUT = Path(__file__).parent / "files"
WHEN = dt.datetime(2026, 1, 1)


def save(book, name):
    book.properties.created = book.properties.modified = WHEN
    book.save(OUT / name)


def payroll_fr():
    book = openpyxl.Workbook()
    book.properties.creator, book.properties.lastModifiedBy = "Olfa Jlassi", "openpyxl"
    s = book.active
    s.title = "Paie décembre"
    s["A1"], s["A2"] = "SOCIÉTÉ EXEMPLE SARL", "État de paie - Décembre 2026"
    s.merge_cells("A1:H1")
    s.append([])
    s.append(["Matricule", "Nom et prénom", "CIN", "N° CNSS", "Date de naissance", "Salaire brut", "Net à payer", "RIB"])
    for i, (name, cin, cnss, born, gross, net, rib) in enumerate([
        ("Trabelsi Mehdi", 8452196, "1234567-01", dt.date(1985, 3, 15), 1850.5, 1520.25, "08006012345678901217"),
        ("Ben Salah Nejla", 7123455, "2234568-02", dt.date(1990, 11, 2), 1100, 980.4, "14043123456789012345"),
        ("Zouari Hatem", 5998877, "3234569-03", dt.date(1979, 6, 30), 1250, 1085.7, "")]):
        s.append([1001 + i, name, cin, cnss, born, gross, net, rib or None])
        s.cell(s.max_row, 3).number_format = "00000000"
    s.append(["Total", None, None, None, None, "=SUM(F5:F7)", "=SUM(G5:G7)"])
    # a second table beside the first, lower down, under titles in another format
    for r, row in enumerate([["Application", "Login", "Mot de\npasse"], ["CNSS", "compta", "tournesol"], ["Banque", "direction", "marguerite"]]):
        for c, v in enumerate(row):
            s.cell(6 + r, 11 + c, v)
    for c in (11, 12, 13):
        s.cell(6, c).font = openpyxl.styles.Font(bold=True, color="FFFFFF")
    s["B5"].comment = Comment("Avance de Mehdi: voir Karim Haddad", "Olfa Jlassi")
    s["J1"] = "ancien code: girafe77"
    s.column_dimensions["J"].hidden = True
    s.append(["Ancien", "Gharbi Sami", 6111222])
    s.row_dimensions[s.max_row].hidden = True
    s["N2"], s["N2"].number_format = "cache-moi 55667788", ";;;"
    s["O1"], s["O1"].number_format = 1.23456789012e11, "General"
    s.oddHeader.center.text = "Confidentiel - Olfa Jlassi"
    hidden = book.create_sheet("Prêts Dupont")
    hidden.append(["Nom", "Montant"]); hidden.append(["Camille Dupont", 5000])
    hidden.sheet_state = "hidden"
    very = book.create_sheet("Archives")
    very.append(["Lucas Martin", "98 452 117"])
    very.sheet_state = "veryHidden"
    book.create_sheet("Zouari Hatem").append(["Solde de congés de Zouari Hatem", 12.5])
    save(book, "paie-fr.xlsx")


def payroll_ar():
    book = openpyxl.Workbook()
    book.properties.creator = "نجلاء بن صالح"
    s = book.active
    s.title = "الأجور"
    s.sheet_view.rightToLeft = True
    for row in [["شركة المثال"], ["كشف الأجور - ديسمبر 2026"], [],
                ["الرقم", "الاسم واللقب", "رقم بطاقة التعريف", "رقم الهاتف", "الوظيفة", "الأجر الصافي", "رقم الحساب البنكي"],
                [1, "محمد الطرابلسي", "08452196", "98452117", "محاسب", 1520.25, "08006012345678901217"],
                [2, "نجلاء بن صالح", "07123455", "22345678", "قابضة", 980.4, "14043123456789012345"]]:
        s.append(row)
    for c, w in zip("ABCDEFG", (8, 20, 18, 14, 12, 14, 26)):
        s.column_dimensions[c].width = w
    save(book, "ajour-ar.xlsx")


def clean():
    book = openpyxl.Workbook()
    s = book.active
    s.title = "TVA"
    for row in [["Mois", "Base", "Taux", "Montant"], ["Janvier", 12000, 0.19, 2280], ["Février", 9800.5, 0.19, 1862.095]]:
        s.append(row)
    save(book, "tva.xlsx")


def word_fr():
    d = docx.Document()
    p = d.core_properties
    p.author, p.last_modified_by, p.comments, p.created, p.modified = "Olfa Jlassi", "python-docx", "", WHEN, WHEN
    d.add_heading("Contrat de travail", 1)
    d.add_paragraph("Entre la société Exemple et Mme Nejla Ben Salah, CIN : 07123455, née le 02/11/1990.")
    split = d.add_paragraph("Contact : M. ")
    split.add_run("Meh").bold = True
    split.add_run("di Trab").italic = True
    split.add_run("elsi, tél. 98 452")
    split.add_run(" 117.")
    t = d.add_table(rows=1, cols=3)
    for c, v in zip(t.rows[0].cells, ["Service", "Identifiant", "Mot de passe"]):
        c.text = v
    for row in [("Sage", "compta", "tournesol"), ("CNSS", "nejla", "marguerite")]:
        for c, v in zip(t.add_row().cells, row):
            c.text = v
    d.add_paragraph("Salaire : 1 850,500 DT par mois.")
    # changes that are still marked, and hidden text
    par = d.add_paragraph("Adresse : ")._p
    par.append(parse_xml(f'<w:del {nsdecls("w")} w:id="1" w:author="Olfa Jlassi"><w:r><w:delText xml:space="preserve">9 rue de Marseille Tunis </w:delText></w:r></w:del>'))
    par.append(parse_xml(f'<w:ins {nsdecls("w")} w:id="2" w:author="Olfa Jlassi"><w:r><w:t>12 rue Ibn Khaldoun, Nabeul</w:t></w:r></w:ins>'))
    r = d.add_paragraph("Fin du document.").add_run(" caché : girafe77")
    r.font.hidden = True
    style = d.styles.add_style("Invisible", WD_STYLE_TYPE.CHARACTER)
    style.font.hidden = True
    d.paragraphs[-1].add_run(" aussi caché 22345678", style="Invisible")
    d.sections[0].header.paragraphs[0].text = "Cabinet Jlassi, 71 234 567"
    d.add_comment(d.paragraphs[1].runs[0], text="Vérifier avec Karim Haddad", author="Olfa Jlassi", initials="OJ")
    # a text box, written twice as Word does
    box = "<w:txbxContent><w:p><w:r><w:t>Zone de texte : Hatem Zouari, 55 667 788</w:t></w:r></w:p></w:txbxContent>"
    ns = 'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" xmlns:v="urn:schemas-microsoft-com:vml"'
    d.add_paragraph()._p.append(parse_xml(f'<w:r {nsdecls("w")} {ns}><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><wps:txbx>{box}</wps:txbx></w:drawing></mc:Choice>'
                                          f"<mc:Fallback><w:pict><v:textbox>{box}</v:textbox></w:pict></mc:Fallback></mc:AlternateContent></w:r>"))
    field = d.add_paragraph("Écrire à ")._p
    for kind, text in (("begin", None), (None, ' HYPERLINK "mailto:secret.lien@exemple.tn" '), ("separate", None), ("text", "la paie"), ("end", None)):
        run = OxmlElement("w:r")
        if kind == "text" or kind is None:
            e = OxmlElement("w:t" if kind else "w:instrText"); e.text = text
        else:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), kind)
        run.append(e); field.append(run)
    d.save(OUT / "contrat-fr.docx")


def word_ar():
    d = docx.Document()
    d.core_properties.author, d.core_properties.comments, d.core_properties.created, d.core_properties.modified = "", "", WHEN, WHEN
    d.add_paragraph("شهادة عمل")
    d.add_paragraph("تشهد شركة المثال أن السيد محمد الطرابلسي، صاحب بطاقة التعريف رقم 08452196، يعمل لديها محاسبًا.")
    t = d.add_table(rows=3, cols=2)
    for r, row in enumerate([("الاسم", "نجلاء بن صالح"), ("رقم الهاتف", "98452117"), ("كلمة السر", "قمر")]):
        for c, v in enumerate(row):
            t.cell(r, c).text = v
    d.save(OUT / "attestation-ar.docx")


def pdf_fr():
    """A payslip with a grid, a text nobody sees, a form field, a note, and a picture on page 2."""
    c = canvas.Canvas(str(OUT / "bulletin-fr.pdf"), pagesize=A4, invariant=1)
    c.setAuthor("Olfa Jlassi"); c.setTitle("Bulletin de paie")
    c.setFont("Helvetica-Bold", 14); c.drawString(50, 790, "BULLETIN DE PAIE - Décembre 2026")
    c.setFont("Helvetica", 10)
    for y, row in zip(range(760, 600, -16), [("Nom et prénom", "Trabelsi Mehdi"), ("CIN", "08452196"), ("N° CNSS", "1234567-01"), ("Adresse", "12 rue Ibn Khaldoun, Nabeul"), ("RIB", "08 006 0123456789012 17")]):
        c.drawString(50, y, row[0]); c.drawString(200, y, row[1])
    x = (50, 200, 290, 380)
    for y, row in zip(range(640, 400, -16), [("Rubrique", "Base", "Taux", "Montant"), ("Salaire de base", "1 850,500", "", "1 850,500"), ("Retenue CNSS", "1 850,500", "9,18 %", "169,876"), ("Impôt", "", "", "160,374"), ("Net à payer", "", "", "1 520,250")]):
        for a, v in zip(x, row):
            c.drawString(a, y, v)
    for y, row in zip(range(540, 400, -16), [("Service", "Login", "Mot de passe"), ("Portail paie", "mtrabelsi", "tournesol"), ("CNSS", "compta", "marguerite")]):
        for a, v in zip(x, row):
            c.drawString(a, y, v)
    t = c.beginText(50, 480); t.setTextRenderMode(3); t.textLine("Texte invisible : Mme Nejla Ben Salah, 22 345 678"); c.drawText(t)
    c.drawString(50, 440, "Observations :")
    c.acroForm.textfield(name="observations", tooltip="Observations", value="Appeler Karim Haddad au 55 667 788", x=150, y=430, width=300, height=20)
    c.showPage()
    c.drawImage(str(_picture()), 50, 500, 200, 100)
    c.showPage()
    c.save()


def pdf_long():
    """A staff list over two pages with its titles on the first one only, cut by a sum, a line across it and a tall gap; then long labels beside amounts."""
    c = canvas.Canvas(str(OUT / "releve-fr.pdf"), pagesize=A4, invariant=1)
    x = (50, 110, 230, 330, 440)
    def line(y, *row):
        for a, v in zip(x, row):
            c.drawString(a, y, v)
    c.setFont("Helvetica", 10)
    c.drawString(50, 800, "Personnel du cabinet"); c.drawString(460, 800, "Page 1")
    line(770, "N°", "Nom", "Prénom", "Mot de passe", "Net")
    line(754, "101", "Zribi", "Nabiha", "tournesol", "1 520,250")
    line(738, "102", "Ghozzi", "Hsouna", "marguerite", "980,400")
    c.drawString(50, 722, "Sous-total du service comptable, arrêté au 31 décembre 2026 par la direction"); c.drawString(440, 722, "2 500,650")
    line(706, "103", "Hammami", "Zoubeir", "caravane", "1 100,000")
    c.drawString(50, 690, "Service des ventes, deuxième étage du bâtiment, ouvert du lundi au vendredi")
    line(674, "104", "Mzoughi", "Dorsaf", "perroquet", "1 250,500")
    line(560, "105", "Khelifi", "Wassim", "girafe", "1 300,000")
    c.showPage(); c.setFont("Helvetica", 10)
    c.drawString(50, 800, "Personnel du cabinet"); c.drawString(460, 800, "Page 2")
    line(770, "106", "Saidani", "Rihab", "noisette", "1 410,000")
    line(754, "107", "Bejaoui", "Aymen", "cannelle", "990,000")
    c.showPage(); c.setFont("Helvetica", 10)
    for y, (label, amount) in zip(range(760, 600, -16), [("Rubriques du résultat de l'exercice", "2026"), ("Ventes de marchandises et prestations de services", "125 430,500"), ("Production immobilisée et subventions reçues", ""), ("Autres produits et transferts de charges", "1 300,250"),
                                                        ("Achats de matières premières et variation des stocks", "48 210,250"), ("Rémunérations du personnel et charges sociales", "39 875,125"), ("Résultat net de l'exercice après impôt", "31 345,375")]):
        c.drawString(50, y, label); c.drawRightString(500, y, amount)
    c.save()


def pdf_form():
    """A form whose fields have names that say nothing, a staff list whose rows take two lines and are centred, and columns too narrow for their text."""
    c = canvas.Canvas(str(OUT / "fiche-fr.pdf"), pagesize=A4, invariant=1)
    c.setFont("Helvetica", 10)
    c.drawString(50, 800, "Fiche de renseignements")
    for n, (y, label, value) in enumerate([(770, "Nom et prénom", "Ghozzi Hsouna"), (745, "Mot de passe", "tournesol"), (720, "Ville", "Nabeul"), (695, "N° CNSS", "")], 1):
        c.drawString(50, y, label)
        c.acroForm.textfield(name=f"Texte{n}", value=value, x=170, y=y - 5, width=200, height=18, fontSize=10)
    c.acroForm.textfield(name="mdp_impots", value="caravane", x=170, y=665, width=200, height=18, fontSize=10)
    for x, label, on in ((50, "CDI", True), (130, "CDD", False)):
        c.acroForm.checkbox(name=label, x=x, y=640, size=12, checked=on); c.drawString(x + 18, 642, label)
    c.setFont("Helvetica", 8)
    def row(y, name, first, second, net):
        c.drawString(50, y, name); c.drawString(170, y + 6, first); c.drawString(170, y - 6, second); c.drawString(330, y, net)
    row(600, "Nom et prénom", "N° Sécurité", "sociale", "Net à payer")
    row(570, "Zribi Nabiha", "2 74 06 38 544", "021 17", "1 785,70")
    row(540, "Hammami Zoubeir", "1 85 03 75 123", "456 91", "2 243,98")
    c.setFont("Helvetica", 10)
    for x, v in ((50, "Salarié"), (110, "N° SS"), (150, "Contrat"), (230, "Brut"), (320, "RIB")):
        c.drawString(x, 500, v)
    for y, name, number, net, rib in ((484, "Mzoughi Dors", "2 90 05 69 CDI", "1,825.482", "08005422058791589062"), (468, "Khelifi Wassi", "1 91 11 38 CDD", "1,965.099", "08002230128916143361")):
        c.drawString(50, y, name); c.drawString(108, y, number); c.drawString(230, y, f"{net} {rib}")
    c.showPage(); c.save()


def pdf_scan():
    c = canvas.Canvas(str(OUT / "scan.pdf"), pagesize=A4, invariant=1)
    c.drawImage(str(_picture()), 50, 500, 200, 100)
    c.showPage(); c.save()


def pdf_locked():
    from reportlab.lib import pdfencrypt
    c = canvas.Canvas(str(OUT / "verrouille.pdf"), pagesize=A4, invariant=1, encrypt=pdfencrypt.StandardEncryption("ouvre", "maitre"))
    c.drawString(50, 700, "Mme Nejla Ben Salah 98 452 117"); c.showPage(); c.save()


def _picture():
    from PIL import Image as Pic
    f = Path(tempfile.gettempdir()) / "dm-pic.png"
    Pic.new("RGB", (60, 30), (11, 127, 124)).save(f)
    return f


def by_libreoffice():
    """The same files saved by another program: LibreOffice's own .xlsx and .docx, its PDF of the Arabic table, and an old .xls."""
    def to(source, target, name):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["soffice", "--headless", "--convert-to", target, "--outdir", d, str(OUT / source)], check=True, capture_output=True)
            (OUT / name).write_bytes(next(Path(d).iterdir()).read_bytes())
    to("paie-fr.xlsx", "xlsx", "paie-fr-lo.xlsx")
    to("contrat-fr.docx", "docx:MS Word 2007 XML", "contrat-fr-lo.docx")
    to("ajour-ar.xlsx", "pdf", "ajour-ar.pdf")
    to("paie-fr.xlsx", "pdf", "paie-fr.pdf")
    to("attestation-ar.docx", "pdf", "attestation-ar.pdf")
    to("contrat-fr.docx", "pdf", "contrat-fr.pdf")
    to("tva.xlsx", "xls", "ancien.xls")
    to("tva.xlsx", "ods", "tva.ods")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for make in (payroll_fr, payroll_ar, clean, word_fr, word_ar, pdf_fr, pdf_long, pdf_form, pdf_scan, pdf_locked, by_libreoffice):
        make()
    print("\n".join(f"{f.name}  {f.stat().st_size}" for f in sorted(OUT.iterdir())))
