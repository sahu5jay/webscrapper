from flask import Flask, render_template, request
from flask_cors import CORS, cross_origin
import requests
from bs4 import BeautifulSoup as bs
from urllib.request import urlopen as uReq
import logging
import pymongo
from pymongo import MongoClient
from urllib.parse import quote_plus
user = quote_plus("jsahu0523_db_user")
pwd = quote_plus("Jay@2000")





logging.basicConfig(filename="scrapper.log", level=logging.INFO)

app = Flask(__name__)

@app.route("/", methods=['GET'])
def homepage():
    return render_template("index.html")

@app.route("/review", methods=['POST', 'GET'])
def index():
    print("Hello")
    if request.method == 'POST':
        try:
            searchString = request.form['content'].replace(" ", "")
            flipkart_url = "https://www.flipkart.com/search?q=" + searchString
            print(flipkart_url)

            uClient = uReq(flipkart_url)
            flipkartPage = uClient.read()
            uClient.close()

            flipkart_html = bs(flipkartPage, "html.parser")

            # UPDATED PRODUCT BOX SELECTOR
            bigboxes = flipkart_html.find_all("div", class_="jIjQ8S")

            print("Total bigboxes:", len(bigboxes))
            # print(bigboxes)
            bigboxes = bigboxes[3:]  # skip ads, junk items

            box = bigboxes[0]
            productLink = "https://www.flipkart.com" + box.find("a", href=True)["href"]

            print("Product URL:", productLink)

            prodRes = requests.get(productLink)
            prodRes.encoding = 'utf-8'
            prod_html = bs(prodRes.text, "html.parser")

            # UPDATED COMMENT BOXES CLASS
            commentboxes = prod_html.find_all('div', {'class': "col x_CUu6"})
            print("Total commentboxes:", len(commentboxes))



            filename = searchString + ".csv"
            fw = open(filename, "w", encoding="utf-8")
            headers = "Product, Customer Name, Rating, Heading, Comment\n"
            fw.write(headers)

            reviews = []

            for commentbox in commentboxes:

                # NAME
                try:
                    name = commentbox.find('p', {'class': 'zJ1ZGa ZDi3w2'}).text
                except:
                    name = "No Name"

                # RATING
                try:
                    rating = commentbox.find('div', {'class': 'MKiFS6 ojKpP6'}).text
                except:
                    rating = "No Rating"

                # HEADING
                try:
                    commentHead = commentbox.find('p', {'class': 'qW2QI1'}).text
                except:
                    commentHead = "No Heading"

                # COMMENT TEXT
                try:
                    custComment = commentbox.find_all('div', {'class': 'G4PxIA'})[0].div.div.text
                except:
                    custComment = "No Comment"

                mydict = {
                    "Product": searchString,
                    "Name": name,
                    "Rating": rating,
                    "CommentHead": commentHead,
                    "Comment": custComment
                }
                reviews.append(mydict)

                # WRITE CSV ROW
                fw.write(f"{searchString},{name},{rating},{commentHead},{custComment}\n")

            fw.close()
            logging.info("Final Reviews: {}".format(reviews))

            mongo_url = f"mongodb+srv://{user}:{pwd}@cluster0.iolqwmh.mongodb.net/?retryWrites=true&w=majority"


            Client = pymongo.MongoClient("mongodb+srv://jsahu0523_db_user:<db_password>@cluster0.iolqwmh.mongodb.net/?appName=Cluster0")
            Client = MongoClient(mongo_url)
            db = Client['scrapper_flip_jay']
            coll_pw_eng = db['scrapper_jay_flip']
            coll_pw_eng.insert_many(reviews)

            return render_template('result.html', reviews = reviews[0:(len(reviews)-1)])

        except Exception as e:
            logging.error("Error occurred: {}".format(str(e)))
            return f"Error occurred: {str(e)}"

    return render_template("index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)
