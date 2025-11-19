import streamlit as st
import preprocessor, helper
import matplotlib.pyplot as plt
import plotly.express as px

# ---------------------------------------------------
# 🌟 App Configuration
# ---------------------------------------------------
st.set_page_config(page_title="📱 WhatsApp Chat Analyzer", layout="wide")

# ---------------------------------------------------
# 🎨 Custom CSS for full styling
# ---------------------------------------------------
st.markdown("""
    <style>
        body, .stApp { background-color: #d0e7ff; color: #1f2937; font-family: 'Inter', sans-serif; }
        [data-testid="stSidebar"] { background: linear-gradient(180deg, #007acc 0%, #0d6efd 100%); color: black; padding-top: 20px; }
        [data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3,label { color: black !important; }
        section[data-testid="stFileUploader"] div[role="button"] { 
            background: linear-gradient(90deg, #00c6ff, #0072ff) !important; color: #ffffff !important; border-radius: 10px !important; padding: 0.7em 1.5em !important; font-weight: 600 !important;
        }
        section[data-testid="stFileUploader"] label, section[data-testid="stFileUploader"] p { color: #ffffff !important; font-weight: 600 !important; font-size: 0.95rem; }
        .stSelectbox, .stTextInput { color: #000000 !important; }
        .stButton > button { background: linear-gradient(90deg, #00d2ff, #0056d2); color: white !important; border-radius: 10px !important; padding: 0.75em 1.5em !important; font-weight: 700 !important; width: 100%; font-size: 1.1rem; }
        .stButton > button:hover { background: linear-gradient(90deg, #0099ff, #003db3); transform: translateY(-3px); }
        div[data-testid="metric-container"] { background: #ffffff; border-radius: 14px; padding: 18px; box-shadow: 0px 4px 12px rgba(0,0,0,0.10); }
        div[data-testid="metric-container"]:hover { transform: translateY(-5px); }
        .stPlotlyChart { background-color: white; border-radius: 14px; padding: 14px; box-shadow: 0 6px 20px rgba(0,0,0,0.1); }
        [data-testid="stDataFrame"] { background-color: white; border-radius: 14px; box-shadow: 0px 4px 10px rgba(0,0,0,0.07); padding: 10px; }
        hr { border: 0; height: 1.5px; background: #d1d5db; margin: 40px 0; }
        h1, h2, h3, h4 { margin-top: 1rem; margin-bottom: 0.7rem; font-weight: 700; }
        footer {visibility: hidden;}
        .footer { text-align: center; padding: 12px 0; color: #94a3b8; font-size: 0.85rem; font-style: italic; user-select: none; }
    </style>
""", unsafe_allow_html=True)

# ---------------------------------------------------
# 📊 Sidebar UI
# ---------------------------------------------------
st.sidebar.title("⚙ Chat Analyzer Settings")
st.sidebar.markdown("Upload an exported WhatsApp chat (.txt) to explore insights.")
st.sidebar.markdown("<small>Export WhatsApp chat with 'Include Media' disabled for best results.</small>", unsafe_allow_html=True)

uploaded_file = st.sidebar.file_uploader("📁 Upload chat file", type=["txt"])

# ---------------------------------------------------
# 🧠 Chat Processing
# ---------------------------------------------------
if uploaded_file is not None:
    try:
        with st.spinner('⏳ Processing your chat, please wait...'):
            bytes_data = uploaded_file.getvalue()
            data = bytes_data.decode("utf-8", errors="replace")

            # Preprocess the chat data
            df = preprocessor.preprocess(data)
            df, thread_summary = helper.detect_threads(df)

            # Prepare user list
            user_list = df['user'].unique().tolist()
            if 'group_notification' in user_list: user_list.remove('group_notification')
            user_list.sort()
            user_list.insert(0, "Overall")

            selected_user = st.sidebar.selectbox("Select user for analysis", user_list)

            if st.sidebar.button("✨ Show Analysis"):
                st.title("📈 WhatsApp Chat Analysis Dashboard")

                # ---------- Basic Stats ----------
                num_messages, words, media_msgs, links = helper.fetch_stats(selected_user, df)
                col1, col2, col3, col4 = st.columns(4)
                card_style = "background: linear-gradient(135deg, {start_color}, {end_color}); color: white; padding: 20px 25px; border-radius: 18px; text-align: center; font-weight: 700; font-size: 1.4rem;"

                with col1: st.markdown(f"<div style='{card_style.format(start_color='#4F46E5', end_color='#4338CA')}'>📩<br><div style='font-size:0.9rem;opacity:0.85;'>Total Messages</div>{num_messages:,}</div>", unsafe_allow_html=True)
                with col2: st.markdown(f"<div style='{card_style.format(start_color='#F97316', end_color='#EA580C')}'>📝<br><div style='font-size:0.9rem;opacity:0.85;'>Total Words</div>{words:,}</div>", unsafe_allow_html=True)
                with col3: st.markdown(f"<div style='{card_style.format(start_color='#10B981', end_color='#047857')}'>🖼<br><div style='font-size:0.9rem;opacity:0.85;'>Media Shared</div>{media_msgs:,}</div>", unsafe_allow_html=True)
                with col4: st.markdown(f"<div style='{card_style.format(start_color='#3B82F6', end_color='#2563EB')}'>🔗<br><div style='font-size:0.9rem;opacity:0.85;'>Links Shared</div>{links:,}</div>", unsafe_allow_html=True)

                st.markdown("---")

                # ---------- Monthly Timeline ----------
                st.subheader("🗓 Monthly Timeline")
                monthly_df = helper.monthly_timeline(selected_user, df)
                if not monthly_df.empty:
                    fig = px.line(monthly_df, x="month_year", y="message_count", markers=True, color_discrete_sequence=["#2563eb"])
                    fig.update_layout(xaxis_title=None, yaxis_title="Messages", template="plotly_white")
                    st.plotly_chart(fig, use_container_width=True)
                else: st.info("No data to show for Monthly Timeline.")

                # ---------- Daily Timeline ----------
                st.subheader("📅 Daily Timeline")
                daily_df = helper.daily_timeline(selected_user, df)
                if not daily_df.empty:
                    fig2 = px.line(daily_df, x="date_only", y="message_count", markers=True, color_discrete_sequence=["#10b981"])
                    fig2.update_layout(xaxis_title=None, yaxis_title="Messages", template="plotly_white")
                    st.plotly_chart(fig2, use_container_width=True)
                else: st.info("No data to show for Daily Timeline.")

                st.markdown("---")

                # ---------- Activity Map ----------
                st.subheader("⏰ Weekly & Monthly Activity")
                busy_day, busy_month = helper.week_activity_map(selected_user, df)
                col1, col2 = st.columns(2)
                with col1: st.markdown("*Messages by Weekday*"); st.bar_chart(busy_day)
                with col2: st.markdown("*Messages by Month*"); st.bar_chart(busy_month)

                st.markdown("---")

                # ---------- Word Cloud ----------

                # ---------- Word Cloud ----------
                st.subheader("🌥 Word Cloud")

                from wordcloud import WordCloud, STOPWORDS
                import matplotlib.pyplot as plt


                def generate_wordcloud(selected_user, df):
                    if selected_user != "Overall":
                        temp_df = df[df['user'] == selected_user]
                    else:
                        temp_df = df

                    text = " ".join(temp_df['message'].dropna().astype(str).tolist())

                    if text.strip() == "":
                        return None

                    stopwords = set(STOPWORDS)
                    wc = WordCloud(
                        width=1200,
                        height=600,
                        background_color="white",  # white background for clarity
                        stopwords=stopwords,
                        colormap="viridis",  # better color mapping
                        max_words=200,
                        contour_width=1,
                        contour_color='steelblue'
                    ).generate(text)

                    return wc


                # Generate the Word Cloud
                wc_fig = generate_wordcloud(selected_user, df)

                if wc_fig:
                    plt.figure(figsize=(12, 6))
                    plt.imshow(wc_fig, interpolation='bilinear')
                    plt.axis('off')
                    st.pyplot(plt.gcf())
                else:
                    st.info("Not enough textual data to generate a word cloud.")

                # ---------- Most Common Words ----------
                st.subheader("🔤 Most Common Words")

                common_df = helper.most_common_words(selected_user, df)

                if not common_df.empty:
                    # Use horizontal bar chart for better readability
                    common_df = common_df.sort_values('count', ascending=True)  # sort ascending for horizontal bar
                    import plotly.express as px

                    fig_words = px.bar(
                        common_df,
                        x='count',
                        y='word',
                        orientation='h',
                        text='count',
                        color='count',
                        color_continuous_scale='Blues',
                        title="Top Most Used Words"
                    )
                    fig_words.update_traces(texttemplate='%{text}', textposition='outside')
                    fig_words.update_layout(
                        xaxis_title="Count",
                        yaxis_title="Word",
                        template="plotly_white",
                        margin=dict(l=100, r=40, t=60, b=40),
                        coloraxis_showscale=False
                    )
                    st.plotly_chart(fig_words, use_container_width=True)
                else:
                    st.info("No words found to display.")

                # ---------- Sentiment ----------
                st.subheader("💬 Sentiment Analysis")
                sentiment_df = helper.sentiment_analysis(selected_user, df)
                if not sentiment_df.empty:
                    fig3 = px.pie(sentiment_df, names='Sentiment', values='Count', title="Message Sentiment Distribution",
                                  color_discrete_sequence=px.colors.qualitative.Safe, hole=0.3)
                    st.plotly_chart(fig3, use_container_width=True)
                else: st.info("No messages suitable for sentiment analysis.")

                st.markdown("---")

                # ---------- Suspicious Messages ----------
                st.subheader("⚠ Suspicious or Violent Messages Detection")
                susp_df = helper.detect_suspicious_messages(df)
                if not susp_df.empty:
                    st.dataframe(susp_df.sort_values('date', ascending=False).reset_index(drop=True))
                    csv = susp_df.to_csv(index=False).encode('utf-8')
                    st.download_button("Download suspicious messages CSV", csv, "suspicious_messages.csv")
                    st.caption("Messages flagged as potentially violent, abusive, or threatening. Keyword-based detection — please review manually.")
                else: st.info("No messages flagged as suspicious.")

                st.markdown("---")

                # ---------- Conversation Threads ----------
                st.subheader("🧵 Conversation Threads")
                if not thread_summary.empty:
                    st.dataframe(thread_summary.sort_values('start_time', ascending=False).reset_index(drop=True))
                    try:
                        fig_threads = px.bar(thread_summary, x='start_time', y='messages', color='users',
                                             title='Conversation Threads Over Time', color_discrete_sequence=px.colors.qualitative.Vivid)
                        fig_threads.update_layout(xaxis_title="Thread start", yaxis_title="Messages", template="plotly_white")
                        st.plotly_chart(fig_threads, use_container_width=True)
                    except Exception: st.info("Unable to render threads plot for this dataset.")
                else: st.info("No conversation threads detected.")

                st.markdown("---")

                # ---------- Most Active Users (Improved Horizontal Bar Chart) ----------
                if selected_user == "Overall":
                    st.subheader("👥 Most Active Users")
                    active_df = helper.most_active_users(df)
                    if not active_df.empty:
                        active_df = active_df.sort_values(by='message_count', ascending=True)
                        fig = px.bar(active_df, x='message_count', y='user', orientation='h', text='message_count',
                                     color='message_count', color_continuous_scale='Blues', title="Most Active Users")
                        fig.update_layout(
                            xaxis_title="Number of Messages",
                            yaxis_title="User",
                            coloraxis_showscale=False,
                            template="plotly_white",
                            margin=dict(l=100, r=40, t=60, b=40)
                        )
                        fig.update_traces(texttemplate='%{text}', textposition='outside')
                        st.plotly_chart(fig, use_container_width=True)
                        st.dataframe(active_df.reset_index(drop=True))
                    else: st.info("No user activity found.")

    except Exception as e:
        st.error(f"An error occurred while processing the file: {e}")

else:
    st.info("📤 Upload a WhatsApp exported chat (.txt) using the sidebar to begin analysis.")

# ---------------------------------------------------
# Footer
# ---------------------------------------------------
st.markdown("""
    <div class="footer">
        Developed with ❤ using Streamlit & Python | Version 1.0
    </div>
""", unsafe_allow_html=True)