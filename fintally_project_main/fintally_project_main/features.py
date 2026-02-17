# features.py - Financial Insights and Analytics
from datetime import datetime
from database import (
    get_transaction_summary,
    get_expense_by_category
)
from utils import DateUtils


def auto_insights(user_id):
    """Return list of (level, message) tuples for automatic alerts"""
    insights = []

    start, end = DateUtils.get_current_month_range()
    prev_start, prev_end = DateUtils.get_previous_month_range()

    # ---------- Spending Spike ----------
    current = get_transaction_summary(user_id, start, end)
    previous = get_transaction_summary(user_id, prev_start, prev_end)

    cur_exp = sum(i['total'] for i in current if i['type'] == 'expense')
    prev_exp = sum(i['total'] for i in previous if i['type'] == 'expense')

    if prev_exp > 0:
        diff = ((cur_exp - prev_exp) / prev_exp) * 100
        if diff > 20:
            insights.append(("warning", f"📈 Spending increased {diff:.0f}% vs last month"))

    # ---------- No Activity ----------
    if cur_exp == 0:
        insights.append(("info", "🕵️ No expenses recorded this month"))

    return insights


def financial_insights(user_id):
    """Generate comprehensive financial insights"""
    insights = []

    today = datetime.now()
    start_month, end_month = DateUtils.get_current_month_range()
    prev_start, prev_end = DateUtils.get_previous_month_range()

    current_summary = get_transaction_summary(user_id, start_month, end_month)
    prev_summary = get_transaction_summary(user_id, prev_start, prev_end)

    current_income = sum(i['total'] for i in current_summary if i['type'] == 'income')
    current_expense = sum(i['total'] for i in current_summary if i['type'] == 'expense')
    prev_expense = sum(i['total'] for i in prev_summary if i['type'] == 'expense')

    # Spending comparison
    if prev_expense > 0:
        diff = ((current_expense - prev_expense) / prev_expense) * 100
        if diff > 15:
            insights.append(f"⚠️ Your spending increased by {diff:.1f}% compared to last month.")
        elif diff < -10:
            insights.append(f"✅ Great job! You reduced spending by {abs(diff):.1f}% this month.")

    # Savings rate
    if current_income > 0:
        savings_rate = ((current_income - current_expense) / current_income) * 100
        if savings_rate < 10:
            insights.append(f"💡 Your savings rate is {savings_rate:.1f}%. Try to aim for 20% or more.")
        elif savings_rate > 30:
            insights.append(f"🎉 Excellent! You're saving {savings_rate:.1f}% of your income this month.")

    # No income/expenses
    if current_income == 0:
        insights.append("📊 No income recorded this month. Check your transactions.")
    if current_expense == 0:
        insights.append("💰 No expenses recorded. Great way to save!")

    # Highest spending category
    try:
        expense_categories = {}
        expense_data = get_expense_by_category(user_id, start_month, end_month)
        for row in expense_data:
            expense_categories[row['category']] = row['total']
        
        if expense_categories:
            highest_category = max(expense_categories, key=expense_categories.get)
            highest_amount = expense_categories[highest_category]
            total_expenses = sum(expense_categories.values())
            percent = (highest_amount / total_expenses) * 100
            insights.append(f"🔍 {highest_category} is your top spending category ({percent:.0f}% of expenses).")
    except:
        pass

    return insights
