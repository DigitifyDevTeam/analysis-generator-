import uuid

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class AnalysisType(models.TextChoices):
    HPC = "hpc", "HPC"
    THCX = "thcx", "THC-X"
    SANS_THC = "sans_thc", "Sans THC"


def analysis_pdf_upload_to(instance, filename):
    safe_lot = "".join(ch for ch in instance.lot_number if ch.isalnum() or ch in "._-")
    return f"analyses/{instance.public_id}_{safe_lot or 'lot'}.pdf"


class Analysis(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    analysis_type = models.CharField(max_length=20, choices=AnalysisType.choices)

    product_name = models.CharField("Nom du produit", max_length=200)
    product_identification = models.CharField("Identification du produit", max_length=200)
    lot_number = models.CharField("Numéro de lot", max_length=64)
    sample_type = models.CharField(
        "Type d'échantillon", max_length=120, default="Matières végétales"
    )
    analysis_date = models.DateField("Date de l'analyse")
    analytical_method = models.CharField(
        "Méthode analytique", max_length=64, default="HPLC"
    )

    cbd = models.DecimalField(
        "CBD %",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    thc = models.DecimalField(
        "THC %",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    delta9_thc = models.DecimalField(
        "Δ9-THC %",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    delta8_thc = models.DecimalField(
        "Δ8-THC %",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    cbc = models.DecimalField(
        "CBC %",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    cbg = models.DecimalField(
        "CBG %",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    cbdv = models.DecimalField(
        "CBDv %",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    thcv = models.DecimalField(
        "THCv %",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    cbn = models.DecimalField(
        "CBN %",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    cbl = models.DecimalField(
        "CBL %",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    hpc = models.DecimalField(
        "HPC %",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    thcx = models.DecimalField(
        "THC-X %",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )

    pdf_file = models.FileField(upload_to=analysis_pdf_upload_to, blank=True)
    qr_url = models.URLField(max_length=500, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "analyses"

    def __str__(self):
        return f"{self.get_analysis_type_display()} — {self.product_name} ({self.lot_number})"

    @property
    def public_filename(self):
        """File name expected on originecbd.fr/analyses/ (the QR points to it)."""
        from .public_url import public_filename

        return public_filename(self.product_name, self.analysis_type)

    def cannabinoid_display(self, value):
        if value is None:
            return "n.d"
        return f"{value:.2f}"
