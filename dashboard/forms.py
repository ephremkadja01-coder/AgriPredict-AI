from django import forms


PRIORITIES = [
    ("water", "Pluie et manque d’eau"),
    ("pests", "Ravageurs ou maladies"),
    ("soil", "Fertilité du sol"),
    ("cost", "Coût des intrants"),
    ("none", "Aucun problème particulier"),
]


class ObservationForm(forms.Form):
    year = forms.IntegerField(label="Année de récolte", min_value=1900, max_value=2100)
    yield_value = forms.DecimalField(label="Rendement mesuré", min_value=0, max_digits=14, decimal_places=2)


class EstimateForm(forms.Form):
    area_hectares = forms.DecimalField(
        label="Surface cultivée (hectares)", min_value=0.01, max_digits=10, decimal_places=2,
        initial=1,
    )
    priority = forms.ChoiceField(label="Votre priorité cette saison", choices=PRIORITIES, initial="water")
