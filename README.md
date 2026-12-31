# AXIOM: CAD Risk Check

A web app that gives an indicative Coronary Artery Disease (CAD) score and plain-language health suggestions. It has a Flask back end and an interactive Three.js front end.

> **Status: prototype.** The score currently comes from a placeholder weighted formula (age and cortisol), not a trained model or a clinical formula. A machine learning model trained on NHANES data is planned.

## Run it locally
```bash
pip install -r requirements.txt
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
