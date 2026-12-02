from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "documents"
ASSETS = ROOT / "tmp" / "doc-assets"
OUT.mkdir(parents=True, exist_ok=True)
ASSETS.mkdir(parents=True, exist_ok=True)
DOCX_PATH = OUT / "Library_Book_Circulation_Project_Report_No_Appendices.docx"

NAVY = "16243E"
TEAL = "0D817C"
PALE = "E9F2F1"
GRAY = "D9E0E5"
DARK = "222B36"


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_margins(cell, top=90, start=110, bottom=90, end=110):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    margins = tc_pr.first_child_found_in("w:tcMar")
    if margins is None:
        margins = OxmlElement("w:tcMar")
        tc_pr.append(margins)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = margins.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            margins.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def add_page_field(paragraph):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    value = OxmlElement("w:t")
    value.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for item in (begin, instr, separate, value, end):
        run._r.append(item)


def add_toc_field(paragraph):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\o "1-2" \\h \\z \\u '
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    value = OxmlElement("w:t")
    value.text = "Right-click and update this table of contents in Word if the page numbers are not shown."
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for item in (begin, instr, separate, value, end):
        run._r.append(item)


def add_external_link(paragraph, text, url):
    rel_id = paragraph.part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), rel_id)
    run = OxmlElement("w:r")
    props = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), TEAL)
    props.append(color)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    props.append(underline)
    run.append(props)
    t = OxmlElement("w:t")
    t.text = text
    run.append(t)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def add_table(doc, headers, rows, widths=None, font_size=9.5):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = False
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        set_cell_shading(cell, NAVY)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_margins(cell)
        for p in cell.paragraphs:
            p.paragraph_format.space_after = Pt(0)
            for run in p.runs:
                run.bold = True
                run.font.name = "Times New Roman"
                run.font.size = Pt(font_size)
                run.font.color.rgb = RGBColor(255, 255, 255)
    for row_index, row in enumerate(rows):
        cells = table.add_row().cells
        for i, text in enumerate(row):
            cells[i].text = str(text)
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            set_cell_margins(cells[i])
            if row_index % 2 == 1:
                set_cell_shading(cells[i], "F2F5F7")
            for p in cells[i].paragraphs:
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.line_spacing = 1.0
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(font_size)
                    run.font.color.rgb = RGBColor.from_string(DARK)
    if widths:
        for row in table.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Inches(width)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def add_caption(doc, text):
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(text)
    return p


def add_body(doc, text, first_bold=None):
    p = doc.add_paragraph(style="Normal")
    if first_bold and text.startswith(first_bold):
        p.add_run(first_bold).bold = True
        p.add_run(text[len(first_bold):])
    else:
        p.add_run(text)
    return p


def add_bullets(doc, items, numbered=False):
    style = "List Number" if numbered else "List Bullet"
    for item in items:
        p = doc.add_paragraph(style=style)
        p.paragraph_format.space_after = Pt(3)
        p.add_run(item)


def add_diagram(path, kind):
    w, h = 1500, 600
    img = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(img)
    font_path = "C:/Windows/Fonts/arial.ttf"
    bold_path = "C:/Windows/Fonts/arialbd.ttf"
    try:
        f_head = ImageFont.truetype(bold_path, 28)
        f_label = ImageFont.truetype(font_path, 22)
        f_small = ImageFont.truetype(font_path, 18)
    except OSError:
        f_head, f_label, f_small = ImageFont.load_default(), ImageFont.load_default(), ImageFont.load_default()

    def box(bounds, title, lines, fill=PALE, outline=TEAL):
        draw.rounded_rectangle(bounds, 18, fill=f"#{fill}", outline=f"#{outline}", width=3)
        x1, y1, x2, _ = bounds
        draw.text((x1 + 18, y1 + 16), title, fill=f"#{NAVY}", font=f_head)
        for i, line in enumerate(lines):
            draw.text((x1 + 18, y1 + 60 + 29 * i), line, fill=f"#{DARK}", font=f_small)

    def arrow(start, end, color=TEAL):
        draw.line((start, end), fill=f"#{color}", width=6)
        import math
        ang = math.atan2(end[1] - start[1], end[0] - start[0])
        size = 19
        p1 = (end[0] - size * math.cos(ang - .45), end[1] - size * math.sin(ang - .45))
        p2 = (end[0] - size * math.cos(ang + .45), end[1] - size * math.sin(ang + .45))
        draw.polygon([end, p1, p2], fill=f"#{color}")

    if kind == "architecture":
        box((40, 235, 320, 390), "User", ["Uses terminal menu", "Selects circulation task"], "F3F6FA")
        box((430, 205, 770, 420), "LibraryApp", ["Reads commands", "Validates input", "Shows catalogue and loans"], "E7F0F4")
        box((885, 80, 1215, 265), "LibraryItem", ["Abstract item model", "Shared fine calculation"], "DCEDEA")
        box((885, 350, 1215, 545), "Loan + LibraryStore", ["Checkout and return record", "Local file persistence"], "F4EFE4", "9C8456")
        box((1260, 70, 1470, 215), "Book", ["14 day loan", "Book fine rule"], "F5F7FA")
        box((1260, 245, 1470, 390), "Journal", ["7 day loan", "Journal fine rule"], "F5F7FA")
        box((1260, 420, 1470, 565), "Thesis", ["30 day loan", "Thesis fine rule"], "F5F7FA")
        arrow((320, 310), (430, 310))
        arrow((770, 270), (885, 180))
        arrow((770, 355), (885, 440), "9C8456")
        arrow((1215, 165), (1260, 142))
        arrow((1215, 175), (1260, 310))
        arrow((1215, 185), (1260, 485))
    elif kind == "classes":
        box((420, 35, 1080, 245), "<<abstract>> LibraryItem", ["id, title, author, loanPeriodDays, checkedOut", "calculateFine(dueDate, returnedOn)", "policy: grace days, rate, and cap"], "DCEDEA")
        box((75, 365, 455, 555), "Book", ["14 day loan", "2 grace days | NGN 100/day", "NGN 5,000 cap"], "F3F6FA")
        box((560, 365, 940, 555), "Journal", ["7 day loan", "0 grace days | NGN 150/day", "NGN 7,500 cap"], "F3F6FA")
        box((1045, 365, 1425, 555), "Thesis", ["30 day loan", "7 grace days | NGN 250/day", "NGN 10,000 cap"], "F3F6FA")
        arrow((565, 245), (275, 365))
        arrow((750, 245), (750, 365))
        arrow((935, 245), (1235, 365))
    else:
        box((40, 200, 300, 370), "1  Select item", ["Find an available ID", "Read item type rules"], "F3F6FA")
        box((410, 200, 690, 370), "2  Check out", ["Capture borrower", "Set due date from type"], "E7F0F4")
        box((800, 200, 1080, 370), "3  Return", ["Read return date", "Calculate fine polymorphically"], "DCEDEA")
        box((1190, 200, 1460, 370), "4  Save record", ["Close loan", "Persist local history"], "F4EFE4", "9C8456")
        arrow((300, 285), (410, 285))
        arrow((690, 285), (800, 285))
        arrow((1080, 285), (1190, 285))
        draw.text((465, 440), "fine = min(cap, max(0, overdue days - grace days) x daily rate)", fill=f"#{NAVY}", font=f_label)
    img.save(path)


def style_document(doc):
    sec = doc.sections[0]
    sec.top_margin = Inches(0.9)
    sec.bottom_margin = Inches(0.85)
    sec.left_margin = Inches(1.0)
    sec.right_margin = Inches(1.0)
    sec.header_distance = Inches(0.45)
    sec.footer_distance = Inches(0.45)
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11.5)
    normal.font.color.rgb = RGBColor.from_string(DARK)
    normal.paragraph_format.line_spacing = 1.1
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for name, size, color in (("Title", 19, NAVY), ("Heading 1", 15, NAVY), ("Heading 2", 13, NAVY), ("Heading 3", 11.5, TEAL)):
        style = styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = name != "Title"
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.space_before = Pt(12 if name != "Title" else 0)
        style.paragraph_format.space_after = Pt(6)
    styles["Caption"].font.name = "Times New Roman"
    styles["Caption"].font.size = Pt(9)
    styles["Caption"].font.italic = True
    styles["Caption"].font.color.rgb = RGBColor.from_string("526170")
    header = sec.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = header.add_run("LIBRARY BOOK CIRCULATION & FINE CALCULATION SYSTEM")
    r.font.name = "Times New Roman"
    r.font.size = Pt(8)
    r.font.color.rgb = RGBColor.from_string("697887")
    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_field(footer)
    for r in footer.runs:
        r.font.name = "Times New Roman"
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor.from_string("697887")
    settings = doc.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)
    sec.different_first_page_header_footer = True
    sec.first_page_header.paragraphs[0].text = ""
    sec.first_page_footer.paragraphs[0].text = ""


def chapter(doc, label, title):
    doc.add_page_break()
    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(label.upper())
    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(title.upper())


def heading(doc, text, level=2):
    return doc.add_paragraph(text, style=f"Heading {level}")


def build():
    architecture_img = ASSETS / "system_architecture.png"
    classes_img = ASSETS / "item_class_hierarchy.png"
    process_img = ASSETS / "circulation_workflow.png"
    add_diagram(architecture_img, "architecture")
    add_diagram(classes_img, "classes")
    add_diagram(process_img, "workflow")

    doc = Document()
    style_document(doc)

    # Cover
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("LAGOS STATE UNIVERSITY, OJO")
    r.bold = True; r.font.name = "Times New Roman"; r.font.size = Pt(15); r.font.color.rgb = RGBColor.from_string(NAVY)
    for text in ("FACULTY OF COMPUTING SCIENCE", "DEPARTMENT OF COMPUTER SCIENCE"):
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text); r.bold = True; r.font.name = "Times New Roman"; r.font.size = Pt(13); r.font.color.rgb = RGBColor.from_string(NAVY)
    doc.add_paragraph()
    p = doc.add_paragraph(style="Title"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("LIBRARY BOOK CIRCULATION & FINE CALCULATION SYSTEM")
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("A Java Terminal Application Demonstrating Object-Oriented Programming")
    r.italic = True; r.font.size = Pt(12); r.font.color.rgb = RGBColor.from_string(TEAL)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("A PROJECT REPORT SUBMITTED TO THE DEPARTMENT OF COMPUTER SCIENCE,\nFACULTY OF COMPUTING SCIENCE, LAGOS STATE UNIVERSITY, OJO,\nIN PARTIAL FULFILMENT OF THE REQUIREMENTS FOR CSC 303").bold = True
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("CSC 303 GROUP PROJECT\n\nGroup Members\n[GROUP MEMBER NAMES AND MATRICULATION NUMBERS TO BE ADDED]\n\nCourse Lecturer: [NAME TO BE ADDED]\nProject Supervisor: [NAME, IF APPLICABLE]\n\nDECEMBER 2026")

    doc.add_page_break()
    p = doc.add_paragraph("DECLARATION", style="Heading 1"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_body(doc, "We declare that this project report titled Library Book Circulation & Fine Calculation System describes work completed by our CSC 303 group. We have acknowledged the sources used and have identified the project rules and assumptions that were selected for the demonstration.")
    add_body(doc, "Group representative: ______________________________________________")
    add_body(doc, "Signature: __________________________    Date: ____________________")
    doc.add_page_break()
    p = doc.add_paragraph("CERTIFICATION", style="Heading 1"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_body(doc, "This is to certify that this project was carried out by the CSC 303 group in the Department of Computer Science, Faculty of Computing Science, Lagos State University, Ojo.")
    for role in ("Project Supervisor", "Course Lecturer", "Group Representative"):
        add_body(doc, f"{role}: ______________________________   Signature: ______________   Date: __________")
    doc.add_page_break()
    p = doc.add_paragraph("ACKNOWLEDGEMENTS", style="Heading 1"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_body(doc, "The group acknowledges the guidance of the course lecturer and project supervisor, and the support of classmates and family during the project. Individual names can be added by the group before submission.")
    doc.add_page_break()
    p = doc.add_paragraph("ABSTRACT", style="Heading 1"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_body(doc, "Library staff need an accurate way to identify available items, record who has borrowed them, determine when they are due, and assess overdue fines consistently. This project implements a Java terminal application for a small library catalogue and its circulation records. Its object model is centred on an abstract LibraryItem class with concrete Book, Journal, and Thesis subclasses. Each subtype supplies a loan duration, a grace period, a daily fine rate, and a maximum fine. The shared fine calculation uses the active item's overridden rules, demonstrating inheritance and runtime polymorphism. The terminal workflow supports catalogue browsing, search, adding an item, checking out an available item, returning a loan, viewing active loans and their estimated fines, reviewing circulation history, and simulating fines for selected dates. Loan records store borrower and circulation dates. The application saves the catalogue and loans in a local serialized data file under the user's home directory and includes starter catalogue records for demonstration. The application was implemented with the Java standard library and packaged as a Windows application image with a bundled Java runtime. The design is intended for coursework demonstration. It does not include member authentication, a database server, simultaneous multi-user access, or fine-payment processing. The report documents requirements, object-oriented design, implementation, manual verification, limitations, and suggested improvements.")
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.add_run("Keywords: ").bold = True; p.add_run("Java, library circulation, inheritance, polymorphism, abstract class, overdue fine, terminal application")

    doc.add_page_break()
    p = doc.add_paragraph("TABLE OF CONTENTS", style="Heading 1"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_toc_field(doc.add_paragraph())
    doc.add_page_break()
    p = doc.add_paragraph("LIST OF TABLES AND FIGURES", style="Heading 1"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_body(doc, "Tables")
    add_bullets(doc, ["Table 3.1 Functional requirements", "Table 3.2 Non-functional requirements", "Table 3.3 Main classes and responsibilities", "Table 3.4 Sample fine policies", "Table 4.1 Manual verification record"])
    add_body(doc, "Figures")
    add_bullets(doc, ["Figure 3.1 System architecture", "Figure 3.2 Item inheritance and polymorphic fine calculation", "Figure 3.3 Circulation workflow"])

    chapter(doc, "Chapter One", "Introduction")
    heading(doc, "1.1 Background to the Study")
    add_body(doc, "A library circulation process records the movement of library materials from the catalogue to a borrower and back again. For each transaction, the system needs to identify the item, associate it with a borrower, set a due date, and close the loan when the item is returned. Where the return is overdue, the library also needs to apply the relevant fine rule. A small project can model these activities in a terminal program while exposing the core data and rules clearly.")
    add_body(doc, "Java supports this design through classes, inheritance, method overriding, and runtime method dispatch. Oracle explains that a variable of a superclass type can refer to subclass objects and that the Java virtual machine selects the overridden method for the actual object at runtime (Oracle, n.d.-a). This project applies that behavior to library materials: a Book, Journal, or Thesis can be handled through the common LibraryItem type, while its own fine policy remains specific to its class.")
    add_body(doc, "The project responds to the CSC 303 assignment to build a Library Book Circulation & Fine Calculation System in Java. Its focus is a working terminal workflow and a visible object-oriented model, rather than a graphical interface or a production library platform.")
    heading(doc, "1.2 Statement of the Problem")
    add_body(doc, "A circulation record that does not consistently connect an item, borrower, checkout date, due date, and return date makes it difficult to know whether an item is available and what fine applies when it is returned late. The assignment also requires the program to demonstrate abstraction and polymorphism through different item types. A design that calculates every fine using one item-independent rate would fail to represent the different rules needed for books, journals, and theses.")
    add_body(doc, "The project therefore needs to preserve a clear catalogue status, prevent an unavailable item from being checked out again, calculate due dates from each item type's loan period, assess overdue fines consistently, and retain circulation records after the application closes.")
    heading(doc, "1.3 Aim and Objectives")
    add_body(doc, "The aim is to design and implement a Java terminal application for managing library item circulation and calculating overdue fines through an object-oriented item hierarchy.")
    add_bullets(doc, ["Model shared catalogue data in an abstract LibraryItem class.", "Implement Book, Journal, and Thesis as concrete subclasses with their own circulation and fine rules.", "Use polymorphism to calculate fines through a common item reference.", "Record checkout, due, and return dates together with borrower information.", "Provide terminal actions for catalogue search, checkout, return, active loans, history, and fine simulation.", "Save catalogue and loan records between application runs.", "Package the Windows application with a bundled Java runtime so it can run without a separate Java installation."], numbered=True)
    heading(doc, "1.4 Significance of the Project")
    add_body(doc, "For the course, the project applies inheritance, abstraction, encapsulation, method overriding, collections, date arithmetic, exception handling, file input and output, and a command-line menu in one small system. The item hierarchy gives the OOP demonstration a concrete responsibility: the same fine-calculation call produces different results for different item subtypes.")
    add_body(doc, "For a user demonstrating the project, the menu makes it possible to show a complete circulation path without navigating a graphical application. The local file retains sample catalogue changes and loan history after exit. For future group work, the item classes isolate policy values, while the terminal interface, loan record, and store have separate responsibilities.")
    heading(doc, "1.5 Scope and Delimitation")
    add_body(doc, "The application covers one local catalogue and its circulation records. It includes sample items, catalogue search, item addition, item availability, checkout, return, active-loan listing, historical records, a live fine estimate for active loans, and a fine calculator that accepts a due date and return date. Records are stored on the computer running the program.")
    add_body(doc, "The application does not provide staff or member accounts, role-based access, a network database, concurrent access from several computers, item-copy counts, renewals, reservations, payment collection, a receipt system, or a graphical user interface. The selected loan periods, grace periods, rates, and caps are demonstration rules chosen for this project. They are not presented as an official policy of Lagos State University or any other library.")
    heading(doc, "1.6 Operational Definition of Terms")
    add_table(doc, ["Term", "Meaning in this project"], [
        ("Catalogue item", "A Book, Journal, or Thesis represented by a unique item ID."),
        ("Circulation", "The checkout and return of a library item by a named borrower."),
        ("Loan", "A record containing the item ID, borrower, checkout date, due date, and return information."),
        ("Grace period", "Overdue days that do not add a fine for an item type."),
        ("Polymorphism", "Calling shared behavior through LibraryItem while the actual subtype supplies its fine rule."),
        ("Fine cap", "The maximum fine the calculation returns for a single loan.")], [1.5, 5.7])
    heading(doc, "1.7 Organisation of the Report")
    add_body(doc, "Chapter One introduces the project and its scope. Chapter Two reviews the relevant concepts and the chosen design approach. Chapter Three describes requirements, architecture, data design, and algorithms. Chapter Four explains the Java implementation and the manual verification performed. Chapter Five summarises the work, states its limitations, and recommends possible extensions. References follow the chapters.")

    chapter(doc, "Chapter Two", "Conceptual Review and Design Approach")
    heading(doc, "2.1 Introduction")
    add_body(doc, "This chapter explains the concepts used to design the circulation system. It describes the circulation record, the abstract item hierarchy, polymorphic fine calculation, local persistence, and a terminal interface. It then explains how those ideas guide the application's boundaries.")
    heading(doc, "2.2 Library Circulation Concepts")
    add_body(doc, "A circulation transaction has an item and a borrower as its main participants. The system records the date on which the borrower receives the item and calculates a due date from the item's loan period. When the item returns, the transaction receives a return date and becomes a completed loan. An active loan has no return date. The item is unavailable while that loan remains active.")
    add_body(doc, "Fine calculation uses the overdue period and the item policy. For this implementation, overdue days equal the calendar days between the due date and the return date. Chargeable days equal the greater of zero and overdue days less the subtype's grace period. The raw fine equals chargeable days multiplied by the daily rate. The returned fine is the lower of the raw fine and the subtype's cap. An early or on-time return produces a fine of zero.")
    heading(doc, "2.3 Object-Oriented Concepts")
    heading(doc, "2.3.1 Abstraction and inheritance", 3)
    add_body(doc, "The abstract LibraryItem class groups the ID, title, author, loan period, and availability state shared by all catalogue items. It leaves item type and fine-policy values to subclasses. Java inheritance lets Book, Journal, and Thesis reuse the shared data and behavior while adding their own definitions (Oracle, n.d.-b). The abstract class cannot represent a complete catalogue record on its own; the program creates one of its concrete subclasses.")
    heading(doc, "2.3.2 Polymorphism", 3)
    add_body(doc, "The application keeps catalogue items in a List<LibraryItem>. When a return or estimate calls item.calculateFine(...), the common method reads the grace period, daily rate, and cap from the actual subtype. The program therefore uses the same calculation flow for all types without a type-specific conditional inside the fine formula. This is method overriding and virtual method invocation, the form of runtime polymorphism described in the Java Tutorials (Oracle, n.d.-a).")
    heading(doc, "2.3.3 Encapsulation and composition", 3)
    add_body(doc, "LibraryItem keeps its identifying data private and exposes controlled getters and availability updates. Loan contains the dates and borrower for one circulation. LibraryData owns collections of items and loans, and LibraryStore reads or writes that data. These objects work together through composition: a library data record contains many catalogue items and many loans, while each Loan refers to an item by its ID.")
    heading(doc, "2.4 Date Handling and Persistence")
    add_body(doc, "The program uses java.time.LocalDate for checkout, due, and return dates. LocalDate represents a date without a time or time zone and uses the ISO-8601 calendar system, which matches the application's date-only circulation rules (Oracle, n.d.-c). The due date is the checkout date plus the selected item's loan period. ChronoUnit.DAYS measures the number of calendar days between the due and return dates.")
    add_body(doc, "LibraryStore saves one LibraryData object with Java object serialization. ObjectOutputStream writes the data object and its contained serializable items and loans; ObjectInputStream restores the saved object when the application starts. The file lives in the user's home directory under .libra-circulate/library-data.bin. A temporary file and atomic move are used where the file system supports it, reducing the chance that an interrupted write replaces a previously complete save. Oracle warns that object deserialization is unsafe for untrusted data (Oracle, n.d.-d). The project therefore treats this local save file as trusted application data and does not accept uploaded or shared serialized files.")
    heading(doc, "2.5 Review of the System Approach")
    add_body(doc, "A terminal application fits the course requirement and keeps the user interaction direct. The console interface accepts one menu choice at a time and reports the result in text. It also avoids bringing in external GUI frameworks. The application uses Java standard-library classes for collections, dates, serialization, paths, and console input.")
    add_body(doc, "The system separates four concerns. LibraryApp handles user input and output. LibraryItem and its subclasses hold catalogue state and fine policy. Loan records a circulation transaction. LibraryStore loads and saves the grouped data. This separation gives the project a readable structure while keeping it small enough for a coursework demonstration.")
    heading(doc, "2.6 Summary")
    add_body(doc, "The design combines a shared abstract item model with subtype-specific policies, date-based due and return processing, loan records, and a local save file. Chapter Three turns these concepts into requirements, architecture, data structures, and algorithms.")

    chapter(doc, "Chapter Three", "System Analysis and Design")
    heading(doc, "3.1 Development Method")
    add_body(doc, "The project follows an incremental implementation approach. The first increment establishes the item hierarchy and fine rules. The next adds loan records and a persistence model. The terminal menu then connects catalogue operations, checkout, return, fine estimation, and history to that model. Packaging places the compiled application and a Java runtime together for Windows use. This sequence keeps the fine calculation testable as a domain method before exposing it through the menu.")
    heading(doc, "3.2 Requirement Analysis")
    heading(doc, "3.2.1 Functional requirements", 3)
    add_table(doc, ["ID", "Requirement", "Expected behavior"], [
        ("FR1", "View catalogue", "Display item IDs, types, titles, authors, loan periods, and availability."),
        ("FR2", "Search catalogue", "Match a query against item ID, title, author, or item type."),
        ("FR3", "Add item", "Create a Book, Journal, or Thesis with a unique ID and required title and author."),
        ("FR4", "Check out", "Reject an unknown or already-loaned ID; record borrower and dates for an available item."),
        ("FR5", "Set due date", "Add the selected item's loan period to its checkout date."),
        ("FR6", "Return item", "Close its active loan, calculate its fine, and restore availability."),
        ("FR7", "View active loans", "List current borrowers, checkout and due dates, overdue state, and estimated fine."),
        ("FR8", "View history", "Show both active and completed circulation records and assessed fines."),
        ("FR9", "Fine simulation", "Calculate a fine for a selected item and supplied due and return dates."),
        ("FR10", "Save state", "Retain items and loan records between application sessions.")], [0.55, 1.45, 5.2], 8.8)
    heading(doc, "3.2.2 Non-functional requirements", 3)
    add_table(doc, ["ID", "Quality", "Requirement"], [
        ("NFR1", "Usability", "Menu labels and prompts should identify the action and required input."),
        ("NFR2", "Correctness", "The fine calculation should use the selected subtype's grace period, rate, and cap."),
        ("NFR3", "Persistence", "A normal application restart should restore previously saved catalogue and loan data."),
        ("NFR4", "Portability", "The Windows package should include a Java runtime so the end user need not install one."),
        ("NFR5", "Maintainability", "Catalogue model, loan record, storage, and terminal interaction should have separate classes."),
        ("NFR6", "Dependency scope", "The application should use the Java standard library and no external runtime framework.")], [0.55, 1.25, 5.4], 8.8)
    heading(doc, "3.3 System Architecture")
    add_body(doc, "Figure 3.1 shows the main components and the direction of their responsibilities. LibraryApp receives commands and calls the domain model. A LibraryItem reference supplies shared catalogue behavior and delegates policy values to its concrete subtype. Loan records one checkout and return. LibraryStore saves the complete catalogue and loan collection.")
    doc.add_picture(str(architecture_img), width=Inches(6.55))
    add_caption(doc, "Figure 3.1: System architecture of Libra Circulate")
    heading(doc, "3.4 Object Model")
    add_body(doc, "Figure 3.2 shows the inheritance relationship at the heart of the assignment. Each concrete class supplies four fine-policy values: loan period, grace period, daily rate, and cap. LibraryItem.calculateFine uses those values in the same calculation for each subtype. The item subclasses do not duplicate the date arithmetic.")
    doc.add_picture(str(classes_img), width=Inches(6.55))
    add_caption(doc, "Figure 3.2: Abstract item class and concrete fine-policy subclasses")
    add_table(doc, ["Class", "Role", "Important data or behavior"], [
        ("LibraryItem", "Abstract superclass", "Shared ID, title, author, loan period, availability, and final fine formula."),
        ("Book", "Concrete item", "14 day loan, 2 grace days, NGN 100 per chargeable day, NGN 5,000 cap."),
        ("Journal", "Concrete item", "7 day loan, no grace period, NGN 150 per overdue day, NGN 7,500 cap."),
        ("Thesis", "Concrete item", "30 day loan, 7 grace days, NGN 250 per chargeable day, NGN 10,000 cap."),
        ("Loan", "Circulation record", "Item snapshot, borrower, checkout date, due date, return date, and assessed fine."),
        ("LibraryData", "Data container", "Lists of LibraryItem and Loan records plus a format version."),
        ("LibraryStore", "Persistence service", "Loads the saved object graph and atomically replaces the data file."),
        ("LibraryApp", "Terminal controller", "Prompts, validates menu input, invokes operations, and formats output.")], [1.2, 1.35, 4.65], 9)
    add_caption(doc, "Table 3.3: Main classes and their responsibilities")
    heading(doc, "3.5 Fine Policy and Calculation")
    add_table(doc, ["Item type", "Loan days", "Grace days", "Daily fine", "Maximum fine"], [
        ("Book", "14", "2", "NGN 100", "NGN 5,000"),
        ("Journal", "7", "0", "NGN 150", "NGN 7,500"),
        ("Thesis", "30", "7", "NGN 250", "NGN 10,000")], [1.1, 1.0, 1.0, 1.55, 1.55])
    add_caption(doc, "Table 3.4: Demonstration loan periods and fine policies")
    add_body(doc, "These values are configurable rules chosen for the coursework version. They are not supplied by a library authority and should be replaced if the lecturer or a partner library specifies another policy.")
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Fine = min(fine cap, max(0, overdue days - grace days) x daily rate)")
    r.bold = True; r.font.color.rgb = RGBColor.from_string(NAVY)
    add_body(doc, "For example, an item returned 14 days after its due date produces NGN 1,200 for a Book (12 chargeable days), NGN 2,100 for a Journal (14 chargeable days), and NGN 1,750 for a Thesis (7 chargeable days). The calculation compares the return date with the due date, so an on-time or early return produces zero.")
    heading(doc, "3.6 Circulation Workflow")
    doc.add_picture(str(process_img), width=Inches(6.55))
    add_caption(doc, "Figure 3.3: Circulation and fine assessment workflow")
    add_body(doc, "At checkout, the application verifies the item ID, verifies that the item is available, and requests a nonblank borrower name. It records today's date as the checkout date and derives the due date from the item's configured loan period. At return, the application finds the active loan, calculates the fine using the current item object, records the return date and fine, and restores the item's availability.")
    heading(doc, "3.7 Data Storage Design")
    add_body(doc, "The system stores one LibraryData object. Its items list contains concrete LibraryItem objects and its loans list contains Loan objects. Every item has a unique ID selected by the user or assigned by the starter catalogue. A Loan snapshots the item ID, title, and type, so the circulation history retains those display fields after the item is returned.")
    add_body(doc, "The file is saved under the current user's home directory in a hidden .libra-circulate folder. A format version field allows the application to reject an unsupported save structure rather than silently treating it as current data. The write first creates a temporary sibling file and then attempts an atomic replacement. The save file is local and is not encrypted or designed for multi-user synchronization.")
    heading(doc, "3.8 User Interface Design")
    add_body(doc, "The user interface presents one numbered menu with ten actions, including exit. Each action prompts for the minimum input it needs, reports invalid or unavailable IDs, and returns to the menu after the operation. Date simulation uses the ISO date form YYYY-MM-DD. The catalogue and loan screens use columns to show related fields together.")
    heading(doc, "3.9 Design Constraints and Ethical Considerations")
    add_body(doc, "The application stores borrower names in a local file. Users should enter only the information needed to demonstrate circulation and should keep the file on a trusted computer. The program does not authenticate users or separate librarian and borrower permissions. It does not transmit records over a network. Before using the design for a real library, the owner would need to review local privacy, retention, access, and backup requirements.")
    heading(doc, "3.10 Summary")
    add_body(doc, "This chapter defined functional and non-functional requirements, assigned responsibilities to the Java classes, documented the fine formula, and described circulation and storage. Chapter Four explains how these designs appear in the implementation and records the verification actually performed.")

    chapter(doc, "Chapter Four", "Implementation and Verification")
    heading(doc, "4.1 Development Environment")
    add_body(doc, "The application is written in Java and uses standard-library classes. The packaged version was built with JDK 17 tools: javac compiles the sources with UTF-8 and lint checks, jar creates the application archive, and jpackage produces a Windows application image with a bundled runtime. The source is organized in the library package under src/library. The implementation has no Maven or Gradle dependency and does not require an external runtime library.")
    heading(doc, "4.2 Implementing the Abstract Item Hierarchy")
    add_body(doc, "LibraryItem is declared abstract. It validates that ID, title, and author contain text and that the loan period is positive. It stores the availability state and provides getters. The abstract methods require subclasses to supply a display type, a policy description, a grace period, a daily rate, and a cap. Book, Journal, and Thesis provide those values through overrides.")
    add_body(doc, "The base class owns the date calculation. It finds the number of overdue calendar days, subtracts the subtype's grace period, clamps negative results to zero, multiplies by the daily fine, and applies the cap. This arrangement keeps the arithmetic consistent while allowing each subclass to apply its own policy. The method is final, so a subclass cannot accidentally replace the shared calculation with a different formula.")
    heading(doc, "4.3 Implementing Loans and Circulation")
    add_body(doc, "Loan captures the item ID, title, and type at checkout together with the borrower's name and dates. The due date is calculated as checkout date plus the item's loan period. An active loan is one whose returnedOn value is null. The close method rejects a repeated close and a return date before checkout, calls the item fine method, stores the return date and assessed amount, and returns that amount to the caller.")
    add_body(doc, "LibraryApp controls the menu and performs boundary checks before changing state. Checkout searches by ID, rejects missing or already-checked-out items, and requires a borrower's name. Return searches for both a catalogue item and an active loan before closing the loan. The active-loans view calculates a current estimate based on today's date without closing the record. The simulation option accepts dates as input for demonstration or policy review.")
    heading(doc, "4.4 Implementing Local Persistence")
    add_body(doc, "LibraryStore loads a starter catalogue when no save file exists. The six starter records include two books, two journals, and two theses. On first launch, the application saves the starter state. Later changes are written to the same user-local file. If a save file cannot be read, the application reports that it could not open the data instead of overwriting the file with a blank catalogue.")
    heading(doc, "4.5 Terminal Interaction")
    add_body(doc, "The application begins by reporting the current date, catalogue size, and number of active loans. It then prints the menu and reads the selected action. Screens show the item status, relevant dates, and fine information. The fine calculator lets a presenter demonstrate type-specific rules without waiting for a real loan to become overdue. Fine output uses the NGN currency code for compatibility with common Windows terminal encodings.")
    heading(doc, "4.6 Manual Verification")
    add_body(doc, "Verification focused on compiling and packaging the program, launching the executable, confirming the starter catalogue appears, exercising fine calculations for each item type, and checking that the application saves its initial local data. A menu-based checkout and return demonstration was also run using an isolated temporary home directory. These are manual smoke checks, not a comprehensive automated test suite or user study.")
    add_table(doc, ["Check", "Input or operation", "Observed result"], [
        ("Compilation", "Run build.ps1, which invokes javac with -Xlint:all.", "The source compiled and jpackage produced the Windows application image."),
        ("Launcher", "Start LibraCirculate.exe and exit from the terminal menu.", "The menu opened and the program exited with code 0."),
        ("Starter catalogue", "Open the catalogue on a fresh temporary user profile.", "Six sample items appeared across all three subclasses."),
        ("Book fine", "B001, due 2026-01-01, returned 2026-01-15.", "14 days overdue; NGN 1,200 after the 2 day grace period."),
        ("Journal fine", "J001, due 2026-01-01, returned 2026-01-15.", "14 days overdue; NGN 2,100 with no grace period."),
        ("Thesis fine", "T001, due 2026-01-01, returned 2026-01-15.", "14 days overdue; NGN 1,750 after the 7 day grace period."),
        ("Portable package", "Inspect the generated ZIP for the launcher and runtime modules.", "The archive contains the application executable, JVM, and runtime modules."),
        ("Data persistence", "Launch with a temporary user home and save on exit.", "The local library data file was created.")], [1.15, 2.4, 3.65], 8.7)
    add_caption(doc, "Table 4.1: Manual verification record for the packaged application")
    heading(doc, "4.7 Limitations of the Verification")
    add_body(doc, "The checks confirm that the Java sources compile, the Windows launcher starts, selected menu flows work, and the tested fine examples match the configured policies. They do not establish correctness for every possible input or state. The project currently has no automated unit-test suite, concurrency test, accessibility study, or evaluation with library staff and borrowers. Future group work should add repeatable tests for duplicate IDs, malformed or corrupted save files, item reuse after return, fine caps, early returns, and multiple sequential loans.")
    heading(doc, "4.8 Discussion")
    add_body(doc, "The implementation demonstrates polymorphism in a business rule rather than only in a display method. A single fine calculation uses behavior supplied by the concrete item. The separation between LibraryItem, Loan, LibraryStore, and LibraryApp also makes the project easier to explain: the data model defines items, the loan captures a transaction, storage preserves state, and the terminal controller manages user interaction.")
    add_body(doc, "The implementation remains deliberately small. The local serialized file supports a demonstration on one computer, but it is not a database or a shared service. The fine-policy amounts are examples and require institutional confirmation before practical use. Chapter Five summarizes the result and recommends a path for further development.")

    chapter(doc, "Chapter Five", "Summary, Conclusion, and Recommendations")
    heading(doc, "5.1 Summary of the Project")
    add_body(doc, "The group designed and implemented a Java terminal application for library catalogue management, item checkout and return, overdue fine calculation, and circulation history. LibraryItem provides shared catalogue fields and a common fine calculation. Book, Journal, and Thesis override their policy values. Loan records the borrower and transaction dates, while LibraryStore persists the data locally. The Windows package includes a Java runtime so the application can launch on a Windows computer without a separate Java installation.")
    heading(doc, "5.2 Summary of Findings")
    add_body(doc, "The fine calculation can use the same formula for all item types because each subtype supplies its own grace days, rate, and maximum amount. For the sample date interval used in manual verification, a 14-day overdue period resulted in NGN 1,200 for a Book, NGN 2,100 for a Journal, and NGN 1,750 for a Thesis. These differences follow from the configured policies. The executable opened and the save file was created in a temporary user profile during smoke checking.")
    heading(doc, "5.3 Conclusion")
    add_body(doc, "The project meets the brief for a Java terminal application focused on library circulation and fine calculation. It provides an abstract item model, concrete Book, Journal, and Thesis types, and polymorphic fine calculation. It supports a small circulation workflow and retains records locally. The project is suitable for a coursework demonstration of object-oriented principles and basic application design, within the limitations described in this report.")
    heading(doc, "5.4 Recommendations")
    add_bullets(doc, [
        "Confirm loan periods, grace periods, rates, and caps with the lecturer or a named library before presenting the rules as official.",
        "Add automated unit tests for fine boundaries, fine caps, checkout validation, return behavior, and persistence restart scenarios.",
        "Replace object serialization with a database or a versioned text format if records must be shared, migrated, or managed across computers.",
        "Add member records and validation rules if borrowers need to be identified consistently across loans.",
        "Add an extension or renewal workflow and define how renewed due dates affect overdue calculations.",
        "Add a payment ledger and receipt only if the assignment requires collecting and reconciling fines.",
        "Add backup, recovery, and access controls before using the program for real borrower information.",
        "Conduct a short usability review with intended users before expanding the interface.",
    ], numbered=True)
    heading(doc, "5.5 Limitations")
    add_body(doc, "The application has no login, shared database, multi-computer access, payment collection, item-copy model, reservation, renewal, or graphical interface. A catalogue ID represents one item. The system stores local object data without encryption. The fine policies are sample rules. Verification was manual and limited to selected flows, so the report makes no claim of formal usability or performance evaluation.")
    heading(doc, "5.6 Suggestions for Further Work")
    add_body(doc, "Future work can refine the item model, add new material types, import catalogue records, store borrowers, support controlled renewals, and create a database-backed service. A later interface could separate catalogue maintenance from the borrower-facing workflow. If the school project expands the number of users, it should first define who may edit records, how the system resolves concurrent updates, and how long personal data remains on the computer.")
    heading(doc, "5.7 Contribution of the Project")
    add_body(doc, "The project provides a small working example in which inheritance and polymorphism directly determine overdue charges. It connects that OOP requirement to the surrounding circulation tasks of setting due dates, closing loans, and saving history. The source organization and build instructions give the group a starting point for future course changes.")

    doc.add_page_break()
    p = doc.add_paragraph("REFERENCES", style="Heading 1"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph("Oracle. (n.d.-a). Polymorphism. The Java Tutorials. Retrieved December 2, 2026, from ")
    add_external_link(p, "https://docs.oracle.com/javase/tutorial/java/IandI/polymorphism.html", "https://docs.oracle.com/javase/tutorial/java/IandI/polymorphism.html")
    p = doc.add_paragraph("Oracle. (n.d.-b). Inheritance. The Java Tutorials. Retrieved December 2, 2026, from ")
    add_external_link(p, "https://docs.oracle.com/javase/tutorial/java/IandI/subclasses.html", "https://docs.oracle.com/javase/tutorial/java/IandI/subclasses.html")
    p = doc.add_paragraph("Oracle. (n.d.-c). LocalDate (Java SE 17 & JDK 17). Java Platform, Standard Edition 17 API Specification. Retrieved December 2, 2026, from ")
    add_external_link(p, "https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/time/LocalDate.html", "https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/time/LocalDate.html")
    p = doc.add_paragraph("Oracle. (n.d.-d). ObjectInputStream (Java SE 17 & JDK 17). Java Platform, Standard Edition 17 API Specification. Retrieved December 2, 2026, from ")
    add_external_link(p, "https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/io/ObjectInputStream.html", "https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/io/ObjectInputStream.html")
    add_body(doc, "CSC 303 group project assignment brief supplied by the project group. (2026). Library Book Circulation & Fine Calculation System.")

    # Keep title and body styles stable and request a field refresh in Word.
    doc.core_properties.title = "Library Book Circulation & Fine Calculation System"
    doc.core_properties.subject = "CSC 303 Java group project report"
    doc.core_properties.author = "CSC 303 Group"
    doc.core_properties.keywords = "Java, library circulation, polymorphism, fine calculation"
    doc.save(DOCX_PATH)
    print(DOCX_PATH)


if __name__ == "__main__":
    build()


