import os
import re
from fpdf import FPDF
from datetime import datetime
import math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io

# ─────────────────────────────────────────────
#  COLOUR PALETTE
# ─────────────────────────────────────────────
NAVY         = (10,  36,  99)    # Deep navy – primary brand
BLUE         = (30,  90, 200)    # Vivid blue – accent
GOLD         = (212, 160,  23)    # Gold – highlight stripe
TEXT_DARK    = (25,  35,  50)
TEXT_MID     = (90, 100, 115)
TEXT_LIGHT   = (160, 170, 180)
BG_LIGHT     = (247, 249, 252)
WHITE        = (255, 255, 255)
DIVIDER      = (220, 225, 235)

# ─────────────────────────────────────────────
#  FONT HELPER
# ─────────────────────────────────────────────
def get_noto_serif_font():
    # Assets are in the root /fonts folder
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    font_dir = os.path.join(base_dir, 'fonts')
    font_path = os.path.join(font_dir, 'NotoSerif-Regular.ttf')
    if not os.path.exists(font_path):
        raise FileNotFoundError(
            f"NotoSerif-Regular.ttf not found in {font_dir}. "
            "Download from https://fonts.google.com/specimen/Noto+Serif "
            "and place it in the 'fonts' folder."
        )
    return font_path


# ─────────────────────────────────────────────
#  PDF CLASS
# ─────────────────────────────────────────────
class ProposalPDF(FPDF):

    # ── persistent margin helpers ──────────────
    CONTENT_LEFT  = 22
    CONTENT_RIGHT = 22

    def header(self):
        """Thin left rule on every page (skip cover)."""
        if self.page_no() == 1:
            return
        # Left accent bar
        self.set_fill_color(*NAVY)
        self.rect(0, 0, 3, self.h, 'F')
        # Running header text
        self.set_font('NotoSerif', 'I', 7.5)
        self.set_text_color(*TEXT_LIGHT)
        self.set_y(7)
        self.set_x(self.CONTENT_LEFT)
        self.cell(0, 5, 'VORTEX Solutions  ·  Private & Confidential', 0, 0, 'R')

    def footer(self):
        if self.page_no() == 1:
            return
        self.set_y(-16)
        self.set_draw_color(*DIVIDER)
        self.set_line_width(0.25)
        self.line(self.CONTENT_LEFT, self.h - 17,
                  self.w - self.CONTENT_RIGHT, self.h - 17)
        self.set_font('NotoSerif', 'I', 7.5)
        self.set_text_color(*TEXT_MID)
        # Separate cells into two calls with X reset to ensure overlap doesn't hide text
        self.set_x(self.CONTENT_LEFT)
        self.cell(0, 8, f'Proposal ID: VOR-{datetime.now().year}', 0, 0, 'L')
        self.set_x(self.CONTENT_LEFT)
        self.cell(0, 8, f'Page {self.page_no()}', 0, 0, 'R')

    # ── COVER PAGE ─────────────────────────────
    def draw_cover_page(self, client_name: str, filename: str):
        self.set_auto_page_break(False)
        self.add_page()
        W, H = self.w, self.h

        # ── Full-bleed dark panel (left 55 %) ──
        self.set_fill_color(*NAVY)
        self.rect(0, 0, W * 0.55, H, 'F')

        # ── Light panel (right 45 %) ────────────
        self.set_fill_color(*BG_LIGHT)
        self.rect(W * 0.55, 0, W * 0.45, H, 'F')

        # ── Gold accent stripe at top ───────────
        self.set_fill_color(*GOLD)
        self.rect(0, 0, W * 0.55, 4, 'F')

        # ── Subtle diagonal watermark lines in navy panel ──
        self.set_draw_color(255, 255, 255)
        self.set_line_width(0.15)
        for i in range(0, int(H) + 60, 18):
            self.line(0, i, W * 0.55, i - 40)

        # ── Company name / brand (top-left) ─────
        self.set_font('NotoSerif', 'B', 11)
        self.set_text_color(*GOLD)
        self.set_xy(14, 16)
        self.cell(0, 6, 'VORTEX SOLUTIONS', 0, 0, 'L')

        # ── Logo (if available) ─────────────────
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        logo_path = os.path.join(base_dir, 'fonts', 'logo.png')
        if os.path.exists(logo_path):
            self.image(logo_path, x=14, y=26, w=40)

        # ── Vertical centred headline block ─────
        # Centre of the left panel vertically
        headline_y = H * 0.38

        self.set_font('NotoSerif', 'B', 46)
        self.set_text_color(*WHITE)
        self.set_xy(14, headline_y)
        self.cell(W * 0.55 - 14, 22, 'PROPOSAL', 0, 0, 'L')

        # Gold rule beneath headline
        self.set_fill_color(*GOLD)
        self.rect(14, headline_y + 26, 50, 2.5, 'F')

        # Sub-line
        self.set_font('NotoSerif', '', 12)
        self.set_text_color(200, 215, 240)
        self.set_xy(14, headline_y + 36)
        self.cell(W * 0.55 - 14, 8, 'Business Solution & Investment Overview', 0, 0, 'L')

        # ── Right panel: client info block ──────
        right_x  = W * 0.55 + 12          # inner padding
        right_w  = W * 0.45 - 18
        info_y   = H * 0.32

        # "Prepared for" label
        self.set_font('NotoSerif', 'I', 9)
        self.set_text_color(*TEXT_MID)
        self.set_xy(right_x, info_y)
        self.cell(right_w, 7, 'PREPARED FOR', 0, 0, 'L')

        # Client name
        self.set_font('NotoSerif', 'B', 18)
        self.set_text_color(*NAVY)
        self.set_xy(right_x, info_y + 8)
        self.multi_cell(right_w, 10, client_name.upper(), 0, 'L')

        # Thin navy rule
        rule_y = self.get_y() + 4
        self.set_fill_color(*NAVY)
        self.rect(right_x, rule_y, right_w * 0.6, 1.5, 'F')

        # ── Meta info (right panel, lower) ──────
        meta_y = rule_y + 10
        meta_items = [
            ('Document Date', datetime.now().strftime('%B %d, %Y')),
            ('Validity',      '30 Days from issuance'),
        ]
        if filename:
            meta_items.append(('Reference', os.path.basename(filename)))

        for label, value in meta_items:
            self.set_font('NotoSerif', 'B', 7.5)
            self.set_text_color(*TEXT_MID)
            self.set_xy(right_x, meta_y)
            self.cell(right_w, 5.5, label.upper(), 0, 0, 'L')
            meta_y += 5.5
            self.set_font('NotoSerif', '', 10)
            self.set_text_color(*TEXT_DARK)
            self.set_xy(right_x, meta_y)
            self.cell(right_w, 6, value, 0, 0, 'L')
            meta_y += 9

        # ── Bottom strip on right panel ──────────
        self.set_fill_color(*NAVY)
        self.rect(W * 0.55, H - 18, W * 0.45, 18, 'F')
        self.set_font('NotoSerif', 'I', 8)
        self.set_text_color(*GOLD)
        self.set_xy(right_x, H - 13)
        self.cell(right_w, 8, 'Confidential — Not for Distribution', 0, 0, 'L')

        # ── Proposal ID at bottom of left panel ──
        self.set_font('NotoSerif', 'I', 8)
        self.set_text_color(160, 180, 220)
        self.set_xy(14, H - 13)
        self.cell(W * 0.55 - 14, 8,
                  f'Proposal ID: VOR-{datetime.now().year}', 0, 0, 'L')

        # restore margins for body pages
        self.set_left_margin(self.CONTENT_LEFT)
        self.set_right_margin(self.CONTENT_RIGHT)
        self.set_auto_page_break(True, margin=22)

    # ── TABLE OF CONTENTS ──────────────────────
    def draw_toc(self, sections: list, start_pages: list):
        self.set_y(36)
        self.set_x(self.CONTENT_LEFT)

        # Title
        self.set_font('NotoSerif', 'B', 24)
        self.set_text_color(*NAVY)
        self.cell(0, 14, 'Table of Contents', 0, 1, 'L')

        # Gold underline
        self.set_fill_color(*GOLD)
        self.rect(self.CONTENT_LEFT, self.get_y(), 35, 2, 'F')
        self.ln(10)

        self.set_font('NotoSerif', '', 11)
        self.set_text_color(*TEXT_DARK)

        for idx, sec in enumerate(sections):
            title = sec.get('title', '').lstrip('IVXLCDM. ')
            pg    = start_pages[idx]

            if self.get_y() > self.h - 32:
                # If we have reserved pages, jump to them. Otherwise add a new one.
                # Find the first section page to know where reserved space ends
                first_sec_pg = start_pages[0] if start_pages else 999
                if self.page < first_sec_pg - 1:
                    self.page += 1
                    self.set_y(30)
                else:
                    self.add_page()
                    self.set_y(30)

            row_y = self.get_y()

            # Index badge
            self.set_fill_color(*NAVY)
            self.set_text_color(*WHITE)
            self.set_font('NotoSerif', 'B', 9)
            self.set_xy(self.CONTENT_LEFT, row_y + 1)
            self.cell(9, 8, str(idx + 1), 0, 0, 'C', fill=True)

            # Section title
            self.set_font('NotoSerif', '', 11)
            self.set_text_color(*TEXT_DARK)
            self.set_xy(self.CONTENT_LEFT + 13, row_y)
            self.cell(130, 10, title, 0, 0, 'L')

            # Dotted leader
            title_end_x = self.CONTENT_LEFT + 13 + self.get_string_width(title) + 3
            dot_end_x   = self.w - self.CONTENT_RIGHT - 16
            if dot_end_x > title_end_x:
                self.set_text_color(*TEXT_LIGHT)
                self.set_font('NotoSerif', '', 9)
                self.set_xy(title_end_x, row_y)
                num_dots = max(0, int((dot_end_x - title_end_x) / 1.6))
                self.cell(dot_end_x - title_end_x, 10, '.' * num_dots, 0, 0, 'L')

            # Page number
            self.set_font('NotoSerif', 'B', 11)
            self.set_text_color(*NAVY)
            self.set_xy(self.w - self.CONTENT_RIGHT - 14, row_y)
            self.cell(14, 10, str(pg), 0, 0, 'R')

            # Hairline divider
            self.set_draw_color(*DIVIDER)
            self.set_line_width(0.15)
            div_y = row_y + 11
            self.line(self.CONTENT_LEFT + 13, div_y,
                      self.w - self.CONTENT_RIGHT, div_y)
            self.set_y(div_y + 2)

    # ── RICH-TEXT WRITER ───────────────────────
    def write_formatted(self, text: str):
        if not text:
            return
        for line in text.split('\n'):
            line = line.strip()
            if not line:
                self.ln(4)
                continue

            is_bullet = line.startswith(('- ', '* '))
            if is_bullet:
                self.set_x(self.CONTENT_LEFT + 6)
                bx, by = self.get_x() - 5, self.get_y() + 3.5
                self.set_fill_color(*BLUE)
                self.rect(bx, by, 2, 2, 'F')
                line = line[2:]

            parts = re.split(r'(\*\*.*?\*\*)', line)
            for part in parts:
                if part.startswith('**') and part.endswith('**'):
                    content = part[2:-2]
                    self.set_font('NotoSerif', 'B')
                    self.set_text_color(*NAVY if len(content) < 50 else TEXT_DARK)
                    self.write(7, content)
                    self.set_font('NotoSerif', '')
                    self.set_text_color(*TEXT_DARK)
                else:
                    self.write(7, part)
            self.ln(7)
        self.ln(2)


# ─────────────────────────────────────────────
#  CHART HELPER
# ─────────────────────────────────────────────
def _to_mp_color(rgb_tuple):
    """Normalize 0-255 RGB tuple to 0-1 for Matplotlib."""
    return tuple(c / 255 for c in rgb_tuple)

def _generate_cost_chart(scenarios: dict, currency: str = "USD") -> io.BytesIO:
    labels = [k.capitalize() for k in scenarios]
    values = list(scenarios.values())
    n      = len(labels)

    bar_colors = [
        _to_mp_color(NAVY),
        _to_mp_color(BLUE),
        _to_mp_color(GOLD),
    ][:n]

    fig, ax = plt.subplots(figsize=(7, 3.8))
    fig.patch.set_facecolor('#F7F9FC')
    ax.set_facecolor('#F7F9FC')

    # Rounded top bars using a custom path or just clean rectangles for now with better styling
    bars = ax.bar(labels, values, color=bar_colors, width=0.6,
                  edgecolor='none', zorder=3, alpha=0.9)

    # Add a subtle glow/shadow effect if possible or just better labels
    for bar, val in zip(bars, values):
        height = bar.get_height()
        ax.annotate(f'${val:,.0f}',
                    xy=(bar.get_x() + bar.get_width() / 2, height),
                    xytext=(0, 5), # 5 points vertical offset
                    textcoords="offset points",
                    ha='center', va='bottom', fontsize=10,
                    color='#19233C', fontweight='bold')

    ax.set_title('PROPOSAL INVESTMENT OVERVIEW', color=(_to_mp_color(NAVY)),
                 fontsize=14, fontweight='bold', pad=20, loc='left')
    
    ax.set_ylabel(f'Investment Amount ({currency})', color='#5A6473', fontsize=9, labelpad=10)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f'{x:,.0f}'))
    ax.tick_params(axis='x', colors='#19233C', labelsize=10, pad=10)
    ax.tick_params(axis='y', colors='#5A6473', labelsize=8)
    
    ax.grid(axis='y', linestyle='-', alpha=0.15, zorder=0, color='#19233C')
    
    # Despine
    for spine in ['top', 'right', 'left']:
        ax.spines[spine].set_visible(False)
    ax.spines['bottom'].set_color(_to_mp_color(DIVIDER))
    ax.spines['bottom'].set_linewidth(1.5)

    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight',
                dpi=200, facecolor='#F7F9FC')
    plt.close(fig)
    buf.seek(0)
    return buf


# ─────────────────────────────────────────────
#  PRICING TABLE
# ─────────────────────────────────────────────
def _render_pricing_section(pdf: ProposalPDF, pricing: dict, currency: str = "USD"):
    line_items = pricing.get('line_items', [])
    if not line_items:
        return

    # Usable width ~166mm. Subtracting margins from 210mm.
    usable = pdf.w - pdf.CONTENT_LEFT - pdf.CONTENT_RIGHT
    
    # Precise column definitions
    COL_W = [10, usable * 0.38, 20, 28, usable - 10 - (usable * 0.38) - 20 - 28]
    COL_NAMES = ['#', 'Requirement Description', 'Hours', f'Investment ({currency})', 'Notes']
    COL_ALIGN = ['C', 'L', 'C', 'R', 'L']

    def draw_row(cells, is_header=False):
        # 1. Calculate max row height needed for these cells
        lh = 6
        max_h = lh
        row_contents = []
        for i, text in enumerate(cells):
            # Split text to check line counts
            lines = pdf.multi_cell(COL_W[i] - 4, lh, str(text), split_only=True)
            row_h = len(lines) * lh
            if row_h > max_h:
                max_h = row_h
            row_contents.append(lines)

        # 2. Check for page break
        if pdf.get_y() + max_h > pdf.h - 25:
            pdf.add_page()
            if not is_header:
                draw_row(COL_NAMES, is_header=True)

        # 3. Draw background
        start_x, start_y = pdf.get_x(), pdf.get_y()
        if is_header:
            pdf.set_fill_color(*NAVY)
            pdf.set_text_color(*WHITE)
            pdf.set_font('NotoSerif', 'B', 9)
        else:
            pdf.set_font('NotoSerif', '', 9)
            pdf.set_text_color(*TEXT_DARK)

        # 4. Actual drawing
        curr_x = start_x
        for i, lines in enumerate(row_contents):
            # Draw cell background and bottom border
            pdf.set_xy(curr_x, start_y)
            pdf.cell(COL_W[i], max_h, "", border='B', fill=is_header, ln=0)
            
            # Draw content with padding
            pdf.set_xy(curr_x + 2, start_y + (max_h - (len(lines) * lh)) / 2) # Vertical center
            pdf.multi_cell(COL_W[i] - 4, lh, str(cells[i]), border=0, align=COL_ALIGN[i])
            curr_x += COL_W[i]
            
        pdf.set_xy(start_x, start_y + max_h)

    # Render Header
    draw_row(COL_NAMES, is_header=True)

    # Render Items
    for i, item in enumerate(line_items):
        # Alternating background for rows
        if i % 2 == 1:
            pdf.set_fill_color(*BG_LIGHT)
        else:
            pdf.set_fill_color(*WHITE)
            
            cells = [
                str(i + 1),
                str(item.get('requirement_id', '')),
                str(item.get('hours', '')),
                f"{item.get('cost', 0):,.2f}",
                str(item.get('notes', ''))
            ]
        draw_row(cells)

    # ── Scenarios summary ──────────────────────
    scenarios = pricing.get('scenarios', {})
    if scenarios:
        pdf.ln(10)
        pdf.set_font('NotoSerif', 'B', 13)
        pdf.set_text_color(*NAVY)
        pdf.cell(0, 9, 'Strategic Investment Scenarios', 0, 1, 'L')
        pdf.set_fill_color(*GOLD)
        pdf.rect(pdf.CONTENT_LEFT, pdf.get_y(), 28, 1.5, 'F')
        pdf.ln(7)

        for label, value in scenarios.items():
            current_y = pdf.get_y()
            pdf.set_font('NotoSerif', 'B', 10.5)
            pdf.set_text_color(*TEXT_MID)
            pdf.set_x(pdf.CONTENT_LEFT + 5)
            pdf.cell(40, 8, f'{label.capitalize()}:', 0, 0, 'L')
            
            pdf.set_font('NotoSerif', 'B', 11)
            pdf.set_text_color(*NAVY)
            pdf.cell(0, 8, f'{value:,.2f} {currency}', 0, 1, 'L')
            pdf.set_y(current_y + 8)

        pdf.ln(12) # Extra gap before chart


# ─────────────────────────────────────────────
#  MAIN BUILDER
# ─────────────────────────────────────────────
def create_proposal_pdf(proposal: dict, filename: str):
    font_path = get_noto_serif_font()

    pdf = ProposalPDF()
    pdf.set_auto_page_break(auto=True, margin=22)
    pdf.add_font('NotoSerif', '',  font_path, uni=True)
    pdf.add_font('NotoSerif', 'B', font_path, uni=True)
    pdf.add_font('NotoSerif', 'I', font_path, uni=True)

    client_name = proposal.get('client', 'Valued Client')
    currency    = proposal.get('currency', 'USD')
    sections    = proposal.get('sections', [])

    # 1 – Cover
    pdf.draw_cover_page(client_name, filename)

    # 2 – Reserve TOC pages
    # Ensure TOC starts on the next page after cover
    toc_start_page = pdf.page_no() + 1
    num_toc_pages = 1
    for _ in range(num_toc_pages):
        pdf.add_page()

    # 3 – Section pages
    section_pages = []
    for sec in sections:
        title = sec.get('title', '')
        content = sec.get('content', '')
        
        # Skip truly empty sections to avoid blank pages
        if not title and not content:
            continue
            
        pdf.add_page()
        pdf.set_left_margin(pdf.CONTENT_LEFT)
        pdf.set_right_margin(pdf.CONTENT_RIGHT)
        section_pages.append(pdf.page_no())

        # Section title area
        pdf.set_y(32)
        pdf.set_font('NotoSerif', 'B', 20)
        pdf.set_text_color(*NAVY)
        pdf.cell(0, 12, title, 0, 1, 'L')

        # Accent underline
        pdf.set_fill_color(*GOLD)
        pdf.rect(pdf.CONTENT_LEFT, pdf.get_y(), 32, 2, 'F')
        pdf.ln(12)

        pdf.set_font('NotoSerif', '', 10.5)
        pdf.set_text_color(*TEXT_DARK)
        content = sec.get('content', '')

        if 'pricing' in title.lower():
            pricing = proposal.get('pricing', {})
            _render_pricing_section(pdf, pricing, currency=currency)

            scenarios = pricing.get('scenarios', {})
            if scenarios:
                pdf.ln(12) # Increased gap
                chart_img = _generate_cost_chart(scenarios, currency=currency)
                chart_w   = min(150, pdf.w - pdf.CONTENT_LEFT - pdf.CONTENT_RIGHT)
                pdf.image(chart_img,
                          x=(pdf.w - chart_w) / 2,
                          w=chart_w)
                pdf.ln(10) # Increased gap after chart

            if content:
                pdf.ln(6)
                pdf.write_formatted(content)
        else:
            pdf.write_formatted(content)

    # 4 – Fill in TOC (navigate back to reserved pages)
    pdf.page = toc_start_page
    pdf.draw_toc(sections, section_pages)

    pdf.output(filename)