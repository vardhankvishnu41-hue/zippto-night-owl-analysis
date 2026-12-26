# Deploy the live dashboard

The app is prepared for Streamlit Community Cloud. It starts from the repository root using `app.py`, reads the committed verified summary files in `outputs/`, and does not require the source dataset ZIP at runtime. The root `requirements.txt` contains its dependencies.

1. Open [Streamlit Community Cloud](https://share.streamlit.io/).
2. Choose **Create app** and **Yup, I have an app**.
3. Select repository `vardhankvishnu41-hue/zippto-night-owl-analysis`, branch `main`, and entrypoint `app.py`.
4. Set the custom subdomain to `zippto-night-owl-analysis` if available, then deploy.
5. Wait for the build to finish. Open the app in a private/incognito window and confirm no sign-in is required. Check the City, Hour band, Launch week and Experiment group filters, the filtered repeat-rate metric, the detail table, the experiment tab and the Ask the analysis box.
6. Copy the final `https://....streamlit.app` app URL. That assigned app URL must be used in the contest portal; it cannot be known before Streamlit assigns it.

The dashboard is public by default when deployed from this public repository. Streamlit's current guide: [Deploy your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).