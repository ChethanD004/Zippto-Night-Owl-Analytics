# Zippto Night Owl Analytics

## Project Overview
An end-to-end data analytics project evaluating the financial performance and business viability of Zippto's midnight-to-4 AM delivery service across four Indian cities.

## Business Objective
Evaluate night delivery performance, unit economics, customer behaviour, refunds, operational efficiency and the impact of a free-delivery experiment. Provide data-driven recommendations to the CFO.

## Dataset
The project uses the Zippto Night Owl v1.1 dataset, including:
- Orders
- Customers
- Stores
- Riders
- Experiment assignments
- Rider and operating cost data

## Analysis Performed
1. Data cleaning and validation
2. City and timestamp standardisation
3. Night versus day unit economics
4. City-level contribution margin analysis
5. Customer repeat and refund analysis
6. Free-delivery experiment evaluation
7. Financial recommendations for the CFO

## Key Findings
- Night operations generated approximately ₹6.68 lakh negative contribution across 29,343 orders.
- Night contribution margin was approximately -₹22.78 per order.
- Day contribution margin was approximately ₹97.17 per order.
- Free delivery increased night orders per assigned customer by approximately 14.85%, but reduced night contribution per assigned customer by approximately ₹19.17.
- The analysis recommends a targeted pilot instead of broad expansion.

## Dashboard
An interactive Streamlit dashboard is included in the dashboard folder.

## Reports
- CFO Business Recommendation Memo
- AI Judgment and Verification Governance Report

## Tools Used
Python, Pandas, NumPy, Streamlit, Plotly and GitHub.

## Recommendation
Continue a controlled, targeted night-delivery pilot rather than expanding the service across all cities.

