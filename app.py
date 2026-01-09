from flask import Flask, render_template, request, redirect, url_for
import requests, pandas
from itertools import zip_longest
import datetime
from datetime import date

app = Flask(__name__)

app.config["send_file_max_age_default"] = 0

api_base_url = "https://grocerieslist-api-vx7o.vercel.app/getitems"
api_base_url_shopping = "https://groceries-items-api.vercel.app/getitems"

def getitems(url):
    try:
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            datafield = pandas.DataFrame(data)
            Item_options = datafield["Item"].unique().tolist()
            records = datafield.to_dict(orient="records")
            return records, Item_options
        else:
            return None
    except requests.exceptions.RequestException:
        return None
    
def getshoppingitems(url):
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json()
        records = pandas.DataFrame(data)
        # records_dic = records.to_dict(orient="dict")
        return records

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/buildlist', methods=["GET", "POST"])
def buildlist():
    results = getitems(api_base_url)
    items, options = results if results else ([], [])

    resultsShopped = getshoppingitems(api_base_url_shopping)
    if not resultsShopped.empty:
        todayShopped = resultsShopped
    else:
        todayShopped = pandas.DataFrame()    
    
    if request.method == "POST":
        Item = request.form.getlist("Item")
        Price = request.form.getlist("Price")
        Number_of_items = request.form.getlist("Number_of_Items")
        
        api_post = "https://groceries-items-api.vercel.app/postitems"

        if Item:
            for row in range(len(Item)):
                Important = request.form.get(f"Important[{row}]", "No") 
                row_data = {
                    "Item": Item[row],
                    "Price": float(Price[row]),
                    "Number_of_items": int(Number_of_items[row]),
                    "Important": Important
                }
                requests.post(api_post, json=row_data)
                
        return redirect(url_for("buildlist"))
    
    today = date.today()
    budget = 4500
    if not todayShopped.empty:
        todayShopped["dates"] = pandas.to_datetime(todayShopped["dates"]).dt.date
        today_todayShopped = todayShopped[todayShopped["dates"] == today]
        todaySumSpent = today_todayShopped["Price"].sum()
    else:
        todaySumSpent = 0

    percentUsed = round((todaySumSpent / budget) * 100, 1) if budget else 0 
    percentUsed = min(percentUsed, 100)

    if percentUsed < 50:
        bar_class = "low"
    elif percentUsed < 80:
        bar_class = "medium"
    else:
        bar_class = "high"  

    return render_template('buildlist.html', items = items, options = options, todaySumSpent = todaySumSpent, percentUsed = percentUsed, bar_class=bar_class)

@app.route('/manage', methods=["GET", "POST"])
def manage_list():
    results = getitems(api_base_url)
    items, options = results if results else ([], [])

    if request.method == "POST":
        form_type = request.form.get("form_type")

        if form_type == "populate":
            Item = request.form.get("Item")
            if Item:
                data = {
                    "Item": Item
                }
                api_put_url = "https://grocerieslist-api-vx7o.vercel.app/postitems"
                try:
                    requests.post(api_put_url, json=data)
                    return redirect(url_for("buildlist"))
                except requests.exceptions.RequestException:
                    return redirect(url_for("buildlist"))
            else:
                return redirect(url_for("buildlist"))
            
        elif form_type == "update":             
            Item = request.form.get("Item")
            if Item:
                data = {
                    "Item": Item
                }
                api_put_url = f"https://grocerieslist-api-vx7o.vercel.app/putitems/{Id}"
                try:
                    requests.put(api_put_url, json=data)
                    return redirect(url_for("buildlist"))
                except requests.exceptions.RequestException:
                    return redirect(url_for("buildlist"))
            else:
                return redirect(url_for("buildlist"))
            
        elif form_type == "delete":             
            Id = request.form.get("Id")
            if Id:
                api_put_url = f"https://grocerieslist-api-vx7o.vercel.app/deleteitems/{Id}"
                try:
                    requests.delete(api_put_url)
                    return redirect(url_for("buildlist"))
                except requests.exceptions.RequestException:
                    return redirect(url_for("buildlist"))
            else:
                return redirect(url_for("buildlist"))
                
    return render_template('manage.html', items = items)

if __name__=='__main__':
    app.run(debug=True)
