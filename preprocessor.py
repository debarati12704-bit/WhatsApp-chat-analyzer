import re
import pandas as pd

def preprocess(data, dayfirst=True):
    """
    Preprocess WhatsApp chat text into a DataFrame.

    Output columns include:
      - date (pd.Timestamp)
      - user (str)
      - message (str)
      - year, month_num, month, day, day_name, hour, minute

    This function tries to handle typical exported WhatsApp formats like:
      12/31/20, 10:45 PM - Name: message
      1/2/2020, 9:05 - Name: message
    """
    # Normalize line endings
    data = data.replace('\r\n', '\n').replace('\r', '\n')

    # Regex to extract timestamp separators. Accepts optional am/pm and 24h format.
    # We'll split using this pattern; re.split will return groups between matches.
    pattern = r'(\d{1,2}/\d{1,2}/\d{2,4}),\s*(\d{1,2}:\d{2}(?:\s?[ap]m)?)\s*-\s*'

    parts = re.split(pattern, data)
    # re.split returns [before_first_match, date1, time1, message1, date2, time2, message2, ...]
    # If the file starts with a match, the first element will be '' and subsequent triplets follow.
    if len(parts) < 4:
        # Fallback: try other common WhatsApp timestamp format (ISO-like) or return empty df
        # Attempt a quick line-by-line parse to avoid crashing
        lines = [l for l in data.splitlines() if l.strip()]
        rows = []
        for line in lines:
            # try to find a timestamp at start
            m = re.match(r'^(\d{1,2}/\d{1,2}/\d{2,4}),\s*(\d{1,2}:\d{2})', line)
            if m:
                rows.append((m.group(1), m.group(2), line[m.end():].lstrip(' -')))
        if not rows:
            return pd.DataFrame(columns=['date','user','message'])
        dates, times, messages = zip(*rows)
    else:
        # drop the element before first match if empty
        if parts[0].strip() == '':
            parts = parts[1:]
        dates = parts[0::3]
        times = parts[1::3]
        messages = parts[2::3]

    # Build DataFrame
    df = pd.DataFrame({'date_str': dates, 'time_str': times, 'raw_message': [m.strip() for m in messages]})

    # Combine and parse datetime
    # Use dayfirst parameter because many exports are day/month/year
    df['date'] = pd.to_datetime(df['date_str'] + ' ' + df['time_str'], errors='coerce', dayfirst=dayfirst)

    # Some entries might parse to NaT; drop them
    df = df.dropna(subset=['date']).reset_index(drop=True)

    # Extract user and message text
    users = []
    msg_texts = []
    for raw in df['raw_message']:
        # A typical user message is "Name: message". Use first colon that separates name from text.
        # Some system messages don't follow this — treat them as group_notification.
        entry = re.split(r'([^:]+?):\s', raw, maxsplit=1)
        # re.split returns ['', name, text] if it matches at beginning; or [raw] if not matched
        if len(entry) >= 3 and entry[1].strip():
            users.append(entry[1].strip())
            msg_texts.append(entry[2].strip())
        else:
            users.append('group_notification')
            msg_texts.append(raw.strip())

    df['user'] = users
    df['message'] = msg_texts

    # Extract date parts for easier grouping
    df['year'] = df['date'].dt.year
    df['month_num'] = df['date'].dt.month
    df['month'] = df['date'].dt.month_name()
    df['day'] = df['date'].dt.day
    df['day_name'] = df['date'].dt.day_name()
    df['hour'] = df['date'].dt.hour
    df['minute'] = df['date'].dt.minute

    # Keep only useful columns
    df = df[['date', 'user', 'message', 'year', 'month_num', 'month', 'day', 'day_name', 'hour', 'minute']].reset_index(drop=True)

    return df