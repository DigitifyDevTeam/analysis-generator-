from django.contrib import messages
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View

from .forms import AnalysisForm
from .models import Analysis, AnalysisType
from .pdf_service import _build_qr_png, generate_analysis_pdf

VALID_TYPES = {choice.value for choice in AnalysisType}


class HomeView(View):
    def get(self, request):
        recent = Analysis.objects.all()[:10]
        return render(
            request,
            "analyses/home.html",
            {
                "types": AnalysisType,
                "recent": recent,
            },
        )


class GenerateView(View):
    def dispatch(self, request, analysis_type, *args, **kwargs):
        if analysis_type not in VALID_TYPES:
            raise Http404("Type d'analyse inconnu.")
        self.analysis_type = analysis_type
        return super().dispatch(request, analysis_type, *args, **kwargs)

    def get(self, request, analysis_type):
        form = AnalysisForm(analysis_type=analysis_type)
        return render(
            request,
            "analyses/generate.html",
            {
                "form": form,
                "analysis_type": analysis_type,
                "type_label": AnalysisType(analysis_type).label,
            },
        )

    def post(self, request, analysis_type):
        form = AnalysisForm(request.POST, analysis_type=analysis_type)
        if not form.is_valid():
            return render(
                request,
                "analyses/generate.html",
                {
                    "form": form,
                    "analysis_type": analysis_type,
                    "type_label": AnalysisType(analysis_type).label,
                },
                status=400,
            )

        analysis = form.save(commit=False)
        analysis.analysis_type = analysis_type

        extras = {
            AnalysisType.HPC: ["hpc", "delta9_thc", "delta8_thc"],
            AnalysisType.THCX: ["thc", "thcx"],
            AnalysisType.SANS_THC: ["delta9_thc", "delta8_thc"],
        }
        for field_name in extras.get(analysis_type, []):
            setattr(analysis, field_name, form.cleaned_data.get(field_name))

        analysis.save()

        try:
            generate_analysis_pdf(analysis)
        except Exception as exc:
            messages.error(request, f"Erreur génération PDF: {exc}")
            return redirect(reverse("analyses:generate", args=[analysis_type]))

        messages.success(request, "Bulletin PDF généré.")
        return redirect(reverse("analyses:detail", args=[analysis.public_id]))


class DetailView(View):
    def get(self, request, public_id):
        analysis = get_object_or_404(Analysis, public_id=public_id)
        return render(
            request,
            "analyses/detail.html",
            {
                "analysis": analysis,
            },
        )


class QrImageView(View):
    def get(self, request, public_id):
        analysis = get_object_or_404(Analysis, public_id=public_id)
        if not analysis.qr_url:
            raise Http404("QR indisponible.")
        return HttpResponse(_build_qr_png(analysis.qr_url), content_type="image/png")
