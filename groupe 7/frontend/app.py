from datetime import timedelta

import httpx
import pandas as pd
import streamlit as st

from energicast.client import Client

st.set_page_config(page_title="EnergiCast · Groupe 7", page_icon="⚡", layout="wide")
st.sidebar.title("⚡ EnergiCast")
st.sidebar.caption("GROUPE 7  /  ÉNERGIE")
page = st.sidebar.radio(
    "Espace", ["Consommation", "Prévisions", "Évaluation", "Surveillance"]
)
st.title(page)
try:
    api = Client()
    meta = api.call("model/info")
    site = st.sidebar.selectbox("Bâtiment", [meta["building_id"]])
    st.sidebar.caption(f"Random Forest · version {meta['version']}")
    if page == "Consommation":
        st.caption("Mesures horaires du bâtiment · kWh")
        end = st.date_input("Fin de la période", pd.Timestamp("2017-12-31").date())
        hours = st.select_slider(
            "Période (heures)", [24, 168, 720, 2160, 8760], value=168
        )
        df = pd.DataFrame(
            api.call("history", end=str(end) + "T23:00:00", hours=hours)
        ).set_index("timestamp")
        a, b, c = st.columns(3)
        a.metric("Total", f"{df.electricity_kwh.sum():,.1f} kWh")
        b.metric("Pointe", f"{df.electricity_kwh.max():.1f} kWh")
        c.metric("Température moyenne", f"{df.temperature.mean():.1f} °C")
        st.line_chart(df.electricity_kwh, color="#008878")
        st.caption(f"{df.index[0]} → {df.index[-1]} · {len(df)} relevés")
        st.dataframe(df)
    elif page == "Prévisions":
        st.caption(
            "Historique de 168 h consécutives requis avant la date choisie. Les températures sont vos hypothèses météo."
        )
        with st.form("forecast"):
            date = st.date_input("Jour de départ", pd.Timestamp("2017-12-31").date())
            hour = st.number_input("Heure locale", 0, 23, 0)
            horizon = st.slider("Horizon (heures)", 1, 24, 24)
            weather = st.text_input(
                "Températures en °C · une valeur constante ou une par heure, séparées par ;",
                "5",
            )
            limit = st.number_input("Seuil de pointe en kWh", 0.0, value=400.0)
            submit = st.form_submit_button("Calculer et expliquer", type="primary")
        if submit:
            start = pd.Timestamp(date) + timedelta(hours=hour)
            end = start - timedelta(hours=1)
            data = pd.DataFrame(api.call("history", end=end.isoformat()))
            if not pd.DatetimeIndex(data.timestamp).equals(
                pd.date_range(end=end, periods=168, freq="h")
            ):
                st.error(
                    "Historique incomplet à cette date. Importer les relevés manquants."
                )
                st.stop()
            temps = [float(t.strip().replace(",", ".")) for t in weather.split(";")]
            if len(temps) == 1:
                temps *= horizon
            req = dict(building_id=site, history=data.electricity_kwh.tolist())
            result = api.call(
                "forecast",
                dict(
                    req,
                    start_timestamp=start.isoformat(),
                    future_temperatures=temps,
                    horizon=horizon,
                ),
            )
            frame = pd.DataFrame(result["forecasts"]).set_index("timestamp")
            st.metric(
                "Consommation prévue", f"{result['total_prediction_kwh']:.1f} kWh"
            )
            st.line_chart(frame.prediction_kwh, color="#008878")
            peaks = frame[frame.prediction_kwh >= limit]
            if len(peaks):
                st.warning(f"{len(peaks)} heure(s) au-dessus ou au niveau du seuil")
                st.dataframe(peaks)
            st.dataframe(frame)
            why = api.call(
                "explain", dict(req, timestamp=start.isoformat(), temperature=temps[0])
            )
            st.subheader("Pourquoi cette première prévision ?")
            st.write(
                f"Référence des arbres {why['base_kwh']:.2f} kWh → prévision {why['prediction_kwh']:.2f} kWh"
            )
            st.caption(
                "Contributions en kWh. lag_1 = dernière heure, rolling_mean_3 = moyenne des trois dernières heures. Ces associations ne démontrent pas une cause."
            )
            st.bar_chart(pd.Series(why["contributions_kwh"], name="kWh").head(8))
    elif page == "Évaluation":
        st.caption(
            "Test historique du modèle initial · température observée · septembre à décembre 2017"
        )
        results = api.call("metrics")
        a, b = st.columns(2)
        a.metric("MAE à une heure", f"{results['one_hour']['mae']:.2f} kWh")
        b.metric(
            "MAE moyenne sur les 24 horizons",
            f"{results['recursive_forecast']['mae']:.2f} kWh",
        )
        df = pd.DataFrame(api.call("evaluation")).set_index("timestamp")
        st.line_chart(df[["electricity_kwh", "prediction", "naive_daily"]])
        st.json(results, expanded=False)
        st.json(meta, expanded=False)
    else:
        if st.button("Actualiser"):
            st.rerun()
        stats = api.call("monitoring")
        for msg in stats["alerts"]:
            st.warning(msg)
        a, b, c = st.columns(3)
        a.metric("Requêtes", stats["requests"])
        b.metric("Erreurs", stats["errors"])
        c.metric("Valeurs prédites", stats["predictions"])
        st.caption(
            "La dérive nécessite 24 observations. Les erreurs prédictives exigent des relevés après prévision."
        )
        pairs = stats.pop("recent_pairs", [])
        if pairs:
            st.subheader("Mesures et prévisions à une heure")
            series = pd.DataFrame(pairs).set_index("ts")[["electricity_kwh", "kwh"]]
            series.columns = ["Mesure (kWh)", "Prévision (kWh)"]
            st.line_chart(series)
        else:
            st.info("En attente de mesures associées à des prévisions antérieures.")
        st.json(stats)
except httpx.HTTPStatusError as exc:
    st.error(
        {
            401: "Accès refusé. Vérifier la clé serveur.",
            422: "Date, données ou nombre de températures incompatible.",
            503: "Service indisponible.",
        }.get(exc.response.status_code, "Erreur de traitement de la demande.")
    )
except httpx.HTTPError:
    st.error("API inaccessible. Vérifier la connexion et le démarrage du backend.")
except (ValueError, KeyError):
    st.error("Vérifiez les valeurs numériques et la configuration du service.")
