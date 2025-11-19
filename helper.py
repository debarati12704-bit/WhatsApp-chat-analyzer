import pandas as pd
from urlextract import URLExtract
from wordcloud import WordCloud, STOPWORDS as WC_STOPWORDS
from textblob import TextBlob
from collections import Counter
from datetime import timedelta
import re

extract = URLExtract()

# Small additional stopwords to remove common tokens that WordCloud/Counter may show
ADDITIONAL_STOPWORDS = {
    'omitted', '<media', '<media', 'media', 'omitted>',
    'https', 'http', 'the', 'to', 'and', 'a', 'an', 'of', 'in', 'is',
    'that', 'this', 'it', 'for', 'on', 'are', 'was', 'with', 'as',
    'i', 'you', 'we', 'he', 'she', 'they', 'but', 'be', 'at', 'by',
    'from', 'or', 'not', 'have', 'has', 'had'
}
STOPWORDS = set(WC_STOPWORDS).union(ADDITIONAL_STOPWORDS)


# ---------------------- Basic Stats ---------------------- #
def fetch_stats(selected_user, df):
    df = df.copy()
    if selected_user != 'Overall':
        df = df[df['user'] == selected_user].copy()
    num_messages = df.shape[0]
    words = df['message'].astype(str).apply(lambda x: len(x.split())).sum()
    media_msgs = df[df['message'].str.lower().str.contains(r'<media omitted>|<attached media>|media omitted', na=False)].shape[0]
    links = df['message'].apply(lambda x: len(extract.find_urls(str(x)))).sum()
    return num_messages, int(words), int(media_msgs), int(links)


# ---------------------- Monthly Timeline ---------------------- #
def monthly_timeline(selected_user, df):
    df = df.copy()
    if selected_user != 'Overall':
        df = df[df['user'] == selected_user].copy()
    if df.empty:
        return pd.DataFrame(columns=['month_year', 'message_count'])
    df['month_year'] = df['date'].dt.to_period('M').astype(str)
    timeline = df.groupby('month_year').count()['message'].reset_index(name='message_count')
    timeline = timeline.sort_values('month_year')
    return timeline


# ---------------------- Daily Timeline ---------------------- #
def daily_timeline(selected_user, df):
    df = df.copy()
    if selected_user != 'Overall':
        df = df[df['user'] == selected_user].copy()
    if df.empty:
        return pd.DataFrame(columns=['date_only', 'message_count'])
    df['date_only'] = df['date'].dt.date
    daily_timeline = df.groupby('date_only').count()['message'].reset_index(name='message_count')
    return daily_timeline


# ---------------------- Activity Map ---------------------- #
def week_activity_map(selected_user, df):
    df = df.copy()
    if selected_user != 'Overall':
        df = df[df['user'] == selected_user].copy()
    # Ensure categories appear in natural order for weekdays/months
    busy_day = df['day_name'].value_counts().reindex(
        ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
        fill_value=0
    )
    busy_month = df['month'].value_counts().reindex(
        pd.date_range("2000-01-01", periods=12, freq='MS').month_name().tolist(),
        fill_value=0
    )
    return busy_day, busy_month


# ---------------------- WordCloud ---------------------- #
def display_wordcloud(selected_user, df):
    df = df.copy()
    if selected_user != 'Overall':
        df = df[df['user'] == selected_user].copy()

    # Exclude media and system messages
    texts = df[~df['message'].isnull()]['message'].astype(str)
    texts = texts[~texts.str.lower().str.contains(r'<media omitted>|<attached media>|media omitted')]

    if texts.empty or texts.str.len().sum() < 20:
        return None

    text = " ".join(texts.tolist())

    # Basic cleaning
    text = re.sub(r'http\S+|www\.\S+', '', text)  # remove urls
    text = re.sub(r'[^\w\s]', '', text)  # remove punctuation
    tokens = [w.lower() for w in text.split() if w.lower() not in STOPWORDS and not w.isnumeric()]
    if not tokens:
        return None

    wc_text = " ".join(tokens)
    wc = WordCloud(width=900, height=450, background_color='white', stopwords=STOPWORDS).generate(wc_text)

    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.imshow(wc, interpolation='bilinear')
    ax.axis("off")
    plt.tight_layout()
    return fig


# ---------------------- Most Common Words ---------------------- #
def most_common_words(selected_user, df, n=20):
    df = df.copy()
    temp = df[~df['message'].isnull()].copy()
    temp = temp[~temp['message'].str.lower().str.contains(r'<media omitted>|<attached media>|media omitted')]
    if selected_user != 'Overall':
        temp = temp[temp['user'] == selected_user].copy()

    words = []
    for message in temp['message'].astype(str):
        cleaned = re.sub(r'[^\w\s]', '', message).lower()
        for w in cleaned.split():
            if w and w not in STOPWORDS and not w.isnumeric():
                words.append(w)
    if not words:
        return pd.DataFrame(columns=['word', 'count'])
    common_df = pd.DataFrame(Counter(words).most_common(n), columns=['word', 'count'])
    return common_df


# ---------------------- Most Active Users ---------------------- #
def most_active_users(df):
    user_count = df['user'].value_counts().reset_index()
    user_count.columns = ['user', 'message_count']
    return user_count


# ---------------------- Sentiment Analysis ---------------------- #
def sentiment_analysis(selected_user, df):
    df = df.copy()
    if selected_user != "Overall":
        df = df[df['user'] == selected_user].copy()
    if df.empty:
        return pd.DataFrame(columns=['Sentiment', 'Count'])

    # Exclude media and very short messages from sentiment
    msgs = df[~df['message'].isnull()]['message'].astype(str)
    msgs = msgs[~msgs.str.lower().str.contains(r'<media omitted>|<attached media>|media omitted')]
    if msgs.empty:
        return pd.DataFrame(columns=['Sentiment', 'Count'])

    sentiments = msgs.apply(lambda msg: TextBlob(msg).sentiment.polarity)
    labels = sentiments.apply(lambda s: 'Positive' if s > 0.05 else ('Negative' if s < -0.05 else 'Neutral'))
    sentiment_summary = labels.value_counts().reset_index()
    sentiment_summary.columns = ['Sentiment', 'Count']
    return sentiment_summary


# ---------------------- Detect Threads ---------------------- #
def detect_threads(df, time_gap_minutes=30):
    """
    Groups messages into conversation threads based on gaps greater than time_gap_minutes.
    Returns the dataframe with a 'thread_id' column and a summary dataframe with:
    start_time, end_time, messages, users
    """
    df = df.copy()
    if 'date' not in df.columns:
        raise ValueError("DataFrame must contain a 'date' datetime column.")

    df = df.sort_values('date').reset_index(drop=True)
    df['time_diff'] = df['date'].diff().fillna(pd.Timedelta(seconds=0))
    df['new_thread'] = df['time_diff'] > timedelta(minutes=time_gap_minutes)
    df['thread_id'] = df['new_thread'].cumsum().astype(int)

    thread_summary = (
        df.groupby('thread_id')
        .agg(
            start_time=('date', 'min'),
            end_time=('date', 'max'),
            messages=('message', 'count'),
            users=('user', lambda x: x.nunique())
        )
        .reset_index()
    )

    return df, thread_summary


# ---------------------- Suspicious Message Detector ---------------------- #
def detect_suspicious_messages(df):
    """
    Flags messages containing violent or threatening language and returns a
    dataframe with which keyword(s) matched and a count (severity).
    """
    df = df.copy()
    threat_keywords = [
        'kill', 'murder', 'attack', 'bomb', 'die', 'blood', 'fight', 'weapon',
        'destroy', 'gun', 'war', 'knife', 'shoot', 'dead', 'suicide', 'terror',
        'threat', 'beat', 'stab', 'explode'
    ]

    pattern = re.compile(r'\b(' + '|'.join(re.escape(k) for k in threat_keywords) + r')\b', flags=re.IGNORECASE)

    def find_keywords(msg):
        if not isinstance(msg, str):
            return []
        return pattern.findall(msg)

    df['matched_keywords'] = df['message'].astype(str).apply(find_keywords)
    df['keyword_count'] = df['matched_keywords'].apply(lambda x: len(list(x)))
    susp_df = df[df['keyword_count'] > 0].copy()

    if susp_df.empty:
        return pd.DataFrame(columns=['user', 'message', 'date', 'matched_keywords', 'keyword_count'])

    susp_df = susp_df[['user', 'message', 'date', 'matched_keywords', 'keyword_count']].sort_values('date', ascending=False).reset_index(drop=True)
    return susp_df