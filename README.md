# AXIOM: CAD Risk Check

A web app that gives an indicative Coronary Artery Disease (CAD) score and plain-language health suggestions. It has a Flask back end and an interactive Three.js front end.

> **Status: prototype.** The score currently comes from a placeholder weighted formula (age and cortisol), not a trained model or a clinical formula. A machine learning model trained on NHANES data is planned.

## Requirements
- Python 3.9 or newer (built and tested on 3.13)
- Flask 3.0 or newer (the only package to install right now: `pip install flask`)
- A modern browser with WebGL (Chrome, Edge, Firefox or Safari)
- An internet connection when the page loads. The 3D scene loads Three.js from the unpkg CDN and the fonts from Google Fonts. Without it, the form still works, but the spheres won't appear.

Planned for the ML stage: pandas, numpy, scikit-learn, joblib and SHAP.

## Run it locally
```bash
pip install flask
python app.py
```
Open http://127.0.0.1:5000

## Where to change the scoring
Open `app.py` and edit the section marked `EDITABLE SECTION`:
- `calculate_cad_score()` holds the scoring logic
- `RANGES` holds the score bands and suggestions
- `LIMITS` holds the allowed input ranges

## Roadmap
- [ ] Train and compare ML models on NHANES data
- [ ] Add more inputs (blood pressure, BMI, lifestyle)
- [ ] Explain each result (which inputs mattered)
- [ ] Find nearby cardiologists

## Disclaimer
General information only, not a diagnosis. It does not replace a doctor. Seek urgent care for chest pain or shortness of breath.
