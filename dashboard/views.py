from decimal import Decimal
from io import StringIO
from urllib.parse import urlencode

import pandas as pd
from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import redirect, render

from .forms import EstimateForm, ObservationForm
from .services import FEATURES, chart_rows, format_yield, load_yield_data, personalized_advice, predict_batch, project_yield


def selection_url(culture: str, country: str, anchor: str = "") -> str:
    query = urlencode({"culture": culture, "country": country})
    return f"/?{query}{('#' + anchor) if anchor else ''}"


def download_csv_template(request):
    response = HttpResponse(",".join(FEATURES) + "\n", content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="modele_parcelles_agripredict.csv"'
    return response


def dashboard(request):
    try:
        data = load_yield_data()
    except (OSError, ValueError, pd.errors.ParserError) as exc:
        return render(request, "dashboard/error.html", {"message": f"Impossible de charger les données agricoles : {exc}"}, status=500)
    if data.empty:
        return render(request, "dashboard/error.html", {"message": "Aucune donnée de rendement n’est disponible."}, status=503)

    cultures = sorted(data["Item"].dropna().unique().tolist())
    requested_culture = request.GET.get("culture", "")
    preferred_culture = "Bambara beans, dry" if "Bambara beans, dry" in cultures else cultures[0]
    culture = requested_culture if requested_culture in cultures else preferred_culture
    countries = sorted(data.loc[data["Item"].eq(culture), "Area"].dropna().unique().tolist())
    requested_country = request.GET.get("country", "")
    preferred_country = "Benin" if "Benin" in countries else countries[0]
    country = requested_country if requested_country in countries else preferred_country

    history = data.loc[data["Item"].eq(culture) & data["Area"].eq(country)].sort_values("Year")
    latest = history.iloc[-1]
    unit = str(latest["Unit"])
    session_observations = request.session.get("agri_observations", {})
    observation_key = f"{country}::{culture}"
    observations = session_observations.get(observation_key, {})
    estimate_form = EstimateForm(request.POST if request.method == "POST" and request.POST.get("action") == "estimate" else None)
    observation_form = ObservationForm()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "batch":
            upload = request.FILES.get("batch_file")
            if upload is None:
                messages.error(request, "Choisissez d’abord un fichier CSV.")
                return redirect(selection_url(culture, country, "analyse-csv"))
            try:
                frame = pd.read_csv(upload)
                results, unavailable = predict_batch(frame)
            except (OSError, ValueError, pd.errors.ParserError) as exc:
                messages.error(request, str(exc))
                return redirect(selection_url(culture, country, "analyse-csv"))
            output = StringIO()
            results.to_csv(output, index=False)
            response = HttpResponse(output.getvalue(), content_type="text/csv; charset=utf-8")
            response["Content-Disposition"] = 'attachment; filename="estimations_agripredict.csv"'
            if unavailable:
                response["X-AgriPredict-Info"] = "Codes culture inconnus : " + ", ".join(unavailable)
            return response
        if action == "observation":
            observation_form = ObservationForm(request.POST)
            if observation_form.is_valid():
                observations[str(observation_form.cleaned_data["year"])] = float(observation_form.cleaned_data["yield_value"])
                session_observations[observation_key] = observations
                request.session["agri_observations"] = session_observations
                messages.success(request, "Votre rendement a été ajouté à la courbe.")
                return redirect(selection_url(culture, country, "mes-rendements"))
            messages.error(request, "Vérifiez l’année et le rendement saisis.")
        elif action == "estimate" and estimate_form.is_valid():
            pass

    area_hectares = estimate_form.cleaned_data["area_hectares"] if estimate_form.is_bound and estimate_form.is_valid() else Decimal("1.00")
    priority = estimate_form.cleaned_data["priority"] if estimate_form.is_bound and estimate_form.is_valid() else "water"
    estimate, estimate_method = project_yield(history)
    advice, comparison = personalized_advice(priority, history, observations)
    production = Decimal(str(estimate)) * area_hectares if "/ha" in unit else None
    production_unit = unit.split("/", maxsplit=1)[0] if "/ha" in unit else ""

    personal_rows = [
        {"year": int(year), "value": float(value), "formatted": format_yield(float(value), unit)}
        for year, value in sorted(observations.items(), key=lambda pair: int(pair[0]))
    ]
    recent = history.sort_values("Year").tail(8).sort_values("Year", ascending=False)
    context = {
        "cultures": cultures,
        "countries": countries,
        "culture": culture,
        "country": country,
        "history": history,
        "latest": latest,
        "unit": unit,
        "start_year": int(history["Year"].min()),
        "end_year": int(latest["Year"]),
        "variation": float(latest["Value"]) - float(history.iloc[0]["Value"]),
        "recent_rows": [{"year": int(row.Year), "value": float(row.Value), "formatted": format_yield(float(row.Value), unit)} for row in recent.itertuples()],
        "chart_rows": chart_rows(history, observations),
        "personal_rows": personal_rows,
        "estimate": estimate,
        "estimate_form": estimate_form,
        "estimate_method": estimate_method,
        "area_hectares": area_hectares,
        "production": production,
        "has_production": production is not None,
        "production_unit": production_unit,
        "advice": advice,
        "comparison": comparison,
        "priority": priority,
        "observation_form": observation_form,
        "climate": [
            {"label": label, "value": round(float(latest[column]), 2)}
            for column, label in [
                ("Precip_Moyenne_Region", "Pluie moyenne (mm)"),
                ("Temp_Moyenne_Annuelle_POWER", "Température moyenne (°C)"),
                ("Rayonnement_Solaire_Moyen", "Rayonnement solaire"),
                ("GWETTOP", "Humidité du sol"),
                ("T2M_MAX", "Température maximale (°C)"),
                ("T2M_MIN", "Température minimale (°C)"),
                ("WS2M", "Vent à 2 m (m/s)"),
                ("PS", "Pression de surface"),
            ]
            if pd.notna(latest[column])
        ],
    }
    return render(request, "dashboard/home.html", context)
