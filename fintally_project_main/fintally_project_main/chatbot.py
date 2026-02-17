from datetime import datetime
import re
from utils import DateUtils
from database import get_expense_by_category, get_transaction_summary


class Chatbot:
    """Simple rule-based chatbot for common finance questions."""

    @staticmethod
    def _quarter_range_for_now():
        now = datetime.now()
        q = (now.month - 1) // 3
        start_month = q * 3 + 1
        start = datetime(now.year, start_month, 1)
        # end is last day of start_month+2
        end_month = start_month + 2
        # compute last day
        from calendar import monthrange
        last_day = monthrange(now.year, end_month)[1]
        end = datetime(now.year, end_month, last_day)
        return start.strftime('%Y-%m-%d'), end.strftime('%Y-%m-%d')

    @staticmethod
    def answer(user_id, message, context=None):
        """Return (response_text, new_context)
        context is a dict used for simple follow-ups (e.g., awaiting price)
        """
        if context is None:
            context = {}

        msg = (message or '').strip().lower()

        # helper: parse date ranges from message
        def parse_date_range(text):
            text = text.lower()
            # last month / this month
            if 'last month' in text:
                return DateUtils.get_last_month_range()
            if 'this month' in text or "current month" in text:
                return DateUtils.get_current_month_range()
            if 'previous month' in text:
                return DateUtils.get_previous_month_range()

            # quarter (q1 2025 or q1 21)
            m = re.search(r"q(\d)\s*(\d{2,4})", text)
            if m:
                q = int(m.group(1))
                yr = int(m.group(2))
                if yr < 100:
                    yr += 2000
                start_month = (q - 1) * 3 + 1
                start = DateUtils.get_month_range(yr, start_month)[0]
                end = DateUtils.get_month_range(yr, start_month + 2)[1]
                return start, end

            # year (in 2023, 2023)
            m = re.search(r"(?:in\s+)?(\d{4})", text)
            if m and ('month' not in text and 'q' not in text):
                yr = int(m.group(1))
                start = f"{yr}-01-01"
                end = f"{yr}-12-31"
                return start, end

            # month name + year e.g., March 2025
            months = { 'january':1,'february':2,'march':3,'april':4,'may':5,'june':6,
                       'july':7,'august':8,'september':9,'october':10,'november':11,'december':12 }
            m = re.search(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s*(\d{4})", text)
            if m:
                mon_str = m.group(1)
                # expand short month
                for name in months:
                    if name.startswith(mon_str):
                        mon = months[name]
                        break
                yr = int(m.group(2))
                start, end = DateUtils.get_month_range(yr, mon)
                return start, end

            # range "from X to Y" where X and Y could be month year or dates
            m = re.search(r"from\s+([a-z0-9\s]+?)\s+to\s+([a-z0-9\s]+)", text)
            if m:
                a = m.group(1).strip()
                b = m.group(2).strip()
                # try parse as month year
                ma = re.search(r"(\w+)\s*(\d{4})", a)
                mb = re.search(r"(\w+)\s*(\d{4})", b)
                if ma and mb:
                    # map month names
                    ma_mon = ma.group(1).lower()
                    mb_mon = mb.group(1).lower()
                    for name in months:
                        if name.startswith(ma_mon):
                            ma_m = months[name]
                            break
                    for name in months:
                        if name.startswith(mb_mon):
                            mb_m = months[name]
                            break
                    ma_y = int(ma.group(2))
                    mb_y = int(mb.group(2))
                    start = DateUtils.get_month_range(ma_y, ma_m)[0]
                    end = DateUtils.get_month_range(mb_y, mb_m)[1]
                    return start, end

            return None

        # follow-up: expecting numeric price for budget recommendation
        if context.get('expecting_price'):
            # extract number
            m = re.search(r"([0-9]+(?:\.[0-9]+)?)", msg)
            if m:
                price = float(m.group(1))
                # naive heuristic: compute last month's discretionary budget
                # try to get last month totals
                start, end = DateUtils.get_last_month_range()
                summary = get_transaction_summary(user_id, start, end)
                income = sum(i['total'] for i in summary if i['type'] == 'income')
                expense = sum(i['total'] for i in summary if i['type'] == 'expense')
                disposable = max(0.0, income - expense)
                # recommend if price <= 20% of disposable
                threshold = disposable * 0.2
                if disposable <= 0:
                    resp = (
                        "I can't find positive disposable income for last month. "
                        "As a general rule, avoid purchases that exceed 5-10% of your monthly income."
                    )
                else:
                    if price <= threshold:
                        resp = f"Looks OK — {price:.2f} is within 20% of your last month's disposable ({disposable:.2f})."
                    else:
                        resp = f"That purchase ({price:.2f}) is large compared to last month's disposable ({disposable:.2f}). Consider waiting or reducing other expenses."

                return resp, {}
            else:
                return "I didn't detect a price. Please type the item price (numbers only).", context

        # Intent: grocery / groceries / food (allows date ranges)
        if 'grocery' in msg or 'grocer' in msg or 'food' in msg:
            parsed = parse_date_range(msg)
            if parsed:
                start, end = parsed
            else:
                start, end = DateUtils.get_last_month_range()
            try:
                data = get_expense_by_category(user_id, start, end)
                # data is expected list of {'category':..., 'total':...}
                # try to find common keys
                match = None
                for row in data:
                    cat = (row.get('category') or '').lower()
                    if 'food' in cat or 'groc' in cat or 'grocery' in cat:
                        match = row
                        break
                if match:
                    amount = match.get('total', 0)
                    return f"You spent ₹{amount:,.2f} on {match.get('category')} for the requested period.", {}
                else:
                    # fallback: sum all expense categories that look like groceries
                    total = 0
                    for row in data:
                        cat = (row.get('category') or '').lower()
                        if any(k in cat for k in ('food', 'groc', 'market', 'super')):
                            total += float(row.get('total', 0) or 0)
                    if total > 0:
                        return f"You spent approximately ₹{total:,.2f} on groceries/food for the requested period.", {}
                    # explicit no-data response
                    return "No data found for groceries/food in the requested period.", {}
            except Exception:
                return "Sorry, I couldn't fetch expense data right now.", {}

        # Intent: savings rate (allows quarter/year/month parsing)
        if 'savings rate' in msg or ('savings' in msg and ('quarter' in msg or 'month' in msg or 'year' in msg)):
            parsed = parse_date_range(msg)
            if parsed:
                start, end = parsed
            else:
                start, end = Chatbot._quarter_range_for_now()
            try:
                summary = get_transaction_summary(user_id, start, end)
                if not summary:
                    return "No transaction data found for the requested period.", {}
                income = sum(i['total'] for i in summary if i['type'] == 'income')
                expense = sum(i['total'] for i in summary if i['type'] == 'expense')
                if income <= 0:
                    return "I don't see income recorded for this period to compute a savings rate.", {}
                savings_rate = ((income - expense) / income) * 100
                return f"Your savings rate for the requested period is {savings_rate:.1f}%.", {}
            except Exception:
                return "Sorry, couldn't compute savings right now.", {}

        # Intent: show transactions for a given period
        if any(k in msg for k in ('show transactions', 'list transactions', 'transactions in', 'show me transactions', 'display transactions')):
            parsed = parse_date_range(msg)
            if parsed:
                start, end = parsed
                resp = f"Showing transactions from {start} to {end}."
                return resp, {'action': {'type': 'show_transactions', 'start': start, 'end': end}}
            else:
                # fallback to last month
                start, end = DateUtils.get_last_month_range()
                resp = f"Showing transactions for last month ({start} to {end})."
                return resp, {'action': {'type': 'show_transactions', 'start': start, 'end': end}}

        # Intent: purchase advice
        if 'should i buy' in msg or ('buy' in msg and 'budget' in msg) or ('should i' in msg and 'buy' in msg):
            # ask follow-up for price
            return (
                "How much is the item? Please type the price (numbers only) and I'll compare to your recent disposable income.",
                {'expecting_price': True}
            )

        # Default response
        return (
            "I can answer things like:\n- 'How much did I spend on groceries last month?'\n- 'Should I buy this item based on my budget?'\n- 'What's my savings rate this quarter?'\nTry one of those.",
            {}
        )
