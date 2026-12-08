import re
from decimal import Decimal, InvalidOperation

from django import forms
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe

from .models import Analysis, AnalysisType
from .pdf_service import sample_name_fits

# Lot number: exactly 6 digits, a dot, 2 digits (e.g. 271523.11).
LOT_NUMBER_RE = re.compile(r"[0-9]{6}\.[0-9]{2}")

COMMON_FIELDS = [
    "product_name",
    "product_identification",
    "lot_number",
    "sample_type",
    "analysis_date",
    "analytical_method",
    "cbd",
    "cbc",
    "cbg",
    "cbdv",
    "thcv",
    "cbn",
    "cbl",
]

TYPE_EXTRA_FIELDS = {
    AnalysisType.HPC: ["hpc", "delta9_thc", "delta8_thc"],
    AnalysisType.THCX: ["thc", "thcx"],
    AnalysisType.SANS_THC: ["delta9_thc", "delta8_thc"],
}

# Field order mirrors the printed bulletin: left column top-down, then right column.
META_LEFT = ["product_identification", "product_name", "lot_number"]
META_RIGHT = ["sample_type", "analysis_date", "analytical_method"]
RESULT_COLUMNS = {
    AnalysisType.HPC: (
        ["cbd", "delta9_thc", "cbc", "cbg", "delta8_thc"],
        ["cbdv", "thcv", "cbn", "cbl", "hpc"],
    ),
    AnalysisType.SANS_THC: (
        ["cbd", "delta9_thc", "cbc", "cbg", "delta8_thc"],
        ["cbdv", "thcv", "cbn", "cbl"],
    ),
    AnalysisType.THCX: (
        ["cbd", "thc", "cbc", "cbg"],
        ["cbdv", "thcv", "cbn", "cbl"],
    ),
}

TYPE_DEFAULTS = {
    AnalysisType.HPC: {
        "product_identification": "Résines CBD sans THC",
        "sample_type": "Matières végétales",
        "analytical_method": "HPLC",
    },
    AnalysisType.THCX: {
        "product_identification": "Résines THC-X",
        "sample_type": "Matières végétales",
        "analytical_method": "HPLC",
    },
    AnalysisType.SANS_THC: {
        "product_identification": "Fleurs de CBD sans THC",
        "sample_type": "Matières végétales",
        "analytical_method": "HPLC",
    },
}

# Suggested values offered in the "type or pick" lists.
SAMPLE_TYPE_CHOICES = ["Matières végétales"]
METHOD_CHOICES = ["HPLC"]
IDENTIFICATION_CHOICES = [d["product_identification"] for d in TYPE_DEFAULTS.values()]

# Result values: a number or "n.d" (printed "n.d" + superscript π on the bulletin).
ND_VALUE = "n.d"
ND_RE = re.compile(r"n\.?\s*d\.?\s*π?", re.IGNORECASE)
RESULT_PATTERN = r"[nN]\.?\s*[dD]\.?\s*π?|[0-9]{1,3}([.,][0-9]{1,2})?"
RESULT_FIELDS = [
    "cbd", "thc", "delta9_thc", "delta8_thc", "cbc", "cbg",
    "cbdv", "thcv", "cbn", "cbl", "hpc", "thcx",
]


class DatalistInput(forms.TextInput):
    """Text input with a <datalist>: the user can type freely or pick a suggestion."""

    def __init__(self, choices=(), attrs=None):
        super().__init__(attrs)
        # choices: list of values, or (value, label) pairs
        self.choices = [c if isinstance(c, tuple) else (c, "") for c in choices]

    def render(self, name, value, attrs=None, renderer=None):
        attrs = dict(attrs or {})
        list_id = f"{attrs.get('id', 'id_' + name)}_choices"
        attrs["list"] = list_id
        html = super().render(name, value, attrs, renderer)
        options = format_html_join(
            "", '<option value="{}">{}</option>', ((v, l) for v, l in self.choices)
        )
        return mark_safe(html + format_html('<datalist id="{}">{}</datalist>', list_id, options))


class ResultField(forms.Field):
    """Cannabinoid result: a number between 0 and 100 (max 2 decimals) or "n.d".

    Cleans to a Decimal, or None for n.d (the PDF prints None as "n.d" + π).
    """

    def __init__(self, *, label=None, **kwargs):
        widget = DatalistInput(
            choices=[(ND_VALUE, "n.dπ — Non détectable (< 0.01)")],
            attrs={
                "placeholder": "ex: 0.61 ou n.d",
                "pattern": RESULT_PATTERN,
                "title": "Un nombre entre 0 et 100 (ex: 0.61) ou n.d",
                "autocomplete": "off",
            },
        )
        super().__init__(label=label, widget=widget, required=True, **kwargs)

    def clean(self, value):
        raw = (value or "").strip()
        if not raw:
            raise forms.ValidationError("Saisissez une valeur ou choisissez n.d.")
        if ND_RE.fullmatch(raw):
            return None
        try:
            number = Decimal(raw.replace(",", "."))
        except InvalidOperation:
            raise forms.ValidationError("Valeur attendue : un nombre (ex: 0.61) ou n.d.")
        if not number.is_finite() or number < 0 or number > 100:
            raise forms.ValidationError("La valeur doit être comprise entre 0 et 100.")
        if number.as_tuple().exponent < -2:
            raise forms.ValidationError("2 décimales maximum.")
        return number.quantize(Decimal("0.01"))


def _unique(values):
    seen, out = set(), []
    for v in values:
        if v and v not in seen:
            seen.add(v)
            out.append(v)
    return out


def _used_values(field_name, analysis_type=None, limit=50):
    qs = Analysis.objects.all()
    if analysis_type:
        qs = qs.filter(analysis_type=analysis_type)
    # Most recent first, de-duplicated in Python (ordering by id defeats distinct()).
    return _unique(qs.order_by("-id").values_list(field_name, flat=True)[:500])[:limit]


class AnalysisForm(forms.ModelForm):
    class Meta:
        model = Analysis
        fields = COMMON_FIELDS
        widgets = {
            "analysis_date": forms.DateInput(attrs={"type": "date"}),
            "product_name": forms.TextInput(attrs={"placeholder": "Nom du produit"}),
            "lot_number": forms.TextInput(
                attrs={
                    "placeholder": "ex: 271523.11",
                    "pattern": r"\d{6}\.\d{2}",
                    "maxlength": "9",
                    "inputmode": "numeric",
                    "title": "6 chiffres, un point, 2 chiffres (ex: 271523.11)",
                }
            ),
        }

    def __init__(self, *args, analysis_type=None, **kwargs):
        self.analysis_type = analysis_type
        super().__init__(*args, **kwargs)
        self.fields["lot_number"].widget.attrs["maxlength"] = "9"  # 6 digits + "." + 2

        # Results: every cannabinoid takes a number or "n.d".
        extras = TYPE_EXTRA_FIELDS.get(analysis_type, [])
        for field_name in [f for f in RESULT_FIELDS if f in self.fields or f in extras]:
            label = str(Analysis._meta.get_field(field_name).verbose_name)
            self.fields[field_name] = ResultField(label=label)

        # Text fields: type freely or pick from a list.
        own_defaults = TYPE_DEFAULTS.get(analysis_type, {})
        datalists = {
            "product_identification": _unique(
                [own_defaults.get("product_identification")]
                + IDENTIFICATION_CHOICES
                + _used_values("product_identification")
            ),
            "product_name": _used_values("product_name", analysis_type),
            "sample_type": _unique(SAMPLE_TYPE_CHOICES + _used_values("sample_type")),
            "analytical_method": _unique(METHOD_CHOICES + _used_values("analytical_method")),
        }
        for name, choices in datalists.items():
            old = self.fields[name].widget
            self.fields[name].widget = DatalistInput(choices=choices, attrs=old.attrs)

        left, right = RESULT_COLUMNS.get(analysis_type, ([], []))
        self.order_fields(META_LEFT + META_RIGHT + left + right)

        defaults = TYPE_DEFAULTS.get(analysis_type, {})
        for key, value in defaults.items():
            if key in self.fields and not self.initial.get(key) and not self.data:
                self.fields[key].initial = value

        for name, field in self.fields.items():
            css = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{css} form-control".strip()

    def clean_product_name(self):
        name = " ".join(self.cleaned_data["product_name"].split())
        if not sample_name_fits(name):
            raise forms.ValidationError(
                "Nom trop long : il doit tenir sur 2 lignes dans la barre « sample name » "
                "du bulletin (environ 40 caractères)."
            )
        return name

    def clean_lot_number(self):
        lot = self.cleaned_data["lot_number"].strip()
        if not LOT_NUMBER_RE.fullmatch(lot):
            raise forms.ValidationError(
                "Format attendu : 6 chiffres, un point, 2 chiffres (ex: 271523.11)."
            )
        return lot

    def clean_analysis_date(self):
        date = self.cleaned_data["analysis_date"]
        if date.weekday() >= 5:  # 5 = samedi, 6 = dimanche
            raise forms.ValidationError(
                "La date d'analyse ne peut pas être un samedi ou un dimanche."
            )
        return date

    def layout(self):
        """Sections of two columns, laid out like the PDF (for the template)."""
        left, right = RESULT_COLUMNS.get(self.analysis_type, ([], []))
        placed = set(META_LEFT + META_RIGHT + left + right)
        leftover = [n for n in self.fields if n not in placed]

        def bound(names):
            return [self[n] for n in names if n in self.fields]

        sections = [
            {"title": "Identification", "columns": [bound(META_LEFT), bound(META_RIGHT)]},
            {"title": "Analyse physico-chimique (%)", "columns": [bound(left), bound(right)]},
        ]
        if leftover:
            sections.append({"title": "Autres champs", "columns": [bound(leftover), []]})
        return sections
