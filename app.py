import streamlit as st
import pandas as pd

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
st.title("Zippto Night Owl")
st.caption("India AI Open | Contribution and experiment analysis")
st.subheader("Since launch")
a,b,c=st.columns(3)
a.metric("Night orders", "29,343")
b.metric("Night share", "16.89%")
c.metric("Night contribution / order", "−₹21.52")
st.subheader("Day versus night")
st.dataframe(pd.DataFrame({"Metric":["Average order value","On-time delivery","Contribution per order","Refund rate"],"Night":["₹475.08","80.31%","−₹21.52","2.72%"],"Day":["₹575.30","66.58%","+₹97.17","1.81%"]}),hide_index=True)
st.subheader("Net GMV by city")
df=pd.DataFrame({"City":["Bengaluru","Mumbai","Gurugram","Hyderabad"],"Net GMV (₹)":[32123771.74,29164027.49,17017372.66,16815852.52]})
st.bar_chart(df.set_index("City"))
st.dataframe(df,hide_index=True)
st.subheader("Experiment results")
st.dataframe(pd.DataFrame({"Group":["Free delivery","Control"],"Assigned users":[21098,20902],"Night orders":[15754,13589],"Night contribution per assigned user (₹)":[27.82,40.30]}),hide_index=True)
st.caption("All assigned users are included, including those with zero orders. Free delivery produced ₹12.48 less night contribution per assigned user.")
st.subheader("Ask the analysis")
question=st.selectbox("Choose a supported question",["Is night delivery profitable?","Which city needs attention?","Did free delivery work?","How do refunds compare?"])
answers={
"Is night delivery profitable?":"Night contribution is −₹21.52 per order versus +₹97.17 during the day, using supplied costs. This is not full accounting profit.",
"Which city needs attention?":"Hyderabad has the lowest night contribution per order (−₹52.14). Test targeted capacity and pricing changes before closing stores.",
"Did free delivery work?":"Night orders per assigned user increased by about 14.85%, but night contribution per assigned user was ₹12.48 lower. Avoid blanket expansion.",
"How do refunds compare?":"The refunded GMV share is 2.72% at night versus 1.81% during the day."}
st.write(answers[question])
st.caption("Answers are based on the prepared analysis, not a live database.")
st.subheader("CFO scenario")
st.caption("Illustrative only: assumes unchanged demand and costs.")
fee=st.slider("Additional fee per night order (₹)",0,50,25)
st.metric("Estimated contribution per order",f"₹{-21.52+fee:.2f}")
st.subheader("Free delivery experiment")
st.write("Night orders per assigned user: 0.7467 free delivery vs 0.6501 control; approximately 14.85% lift. Higher order frequency does not necessarily imply higher profit.")
st.subheader("Recommendation")
st.write("Test targeted pricing and operating-hour pilots before expanding free delivery. Monitor contribution, retention and delivery quality.")
st.caption("Source: prepared analysis of 16 weeks; night = 00:00–04:00 IST. Contribution uses supplied costs, not full accounting profit.")
