from selenium import webdriver
from selenium.webdriver.common.by import By
import re
import pandas as pd
from selenium.common.exceptions import NoSuchElementException

#Define alguns argumentos para colocar no driver
options = webdriver.ChromeOptions()
options.add_argument('--no-sandbox')
options.add_argument('--headless=new')  
#Inicia o driver
driver = webdriver.Chrome(options=options)





#Cria listas para armazenar informações do scrapping
titles = []
star_rating = []
prices = []
descriptions = []
qtde_in_stocks = []
categories = []
images = []



#Inicia o loop pelas paginas do site
for i in range(1,51):

    driver.get(f'https://books.toscrape.com/catalogue/page-{i}.html')
    
    links = []

        
    start_rating_element = driver.find_elements(By.XPATH, "//p[contains(@class, 'star-rating')]")

    title_element = driver.find_elements(By.TAG_NAME,'h3')

    price_element = driver.find_elements(By.XPATH, "//p[contains(@class, 'price_color')]")

    imagens = driver.find_elements(By.XPATH, "//img[@class = 'thumbnail']")

    for element in imagens:
        image = element.get_attribute('src')
        images.append(image)



    for element in price_element:
        prices.append(element.text)




    for element in title_element:
        title= element.find_element(By.TAG_NAME,'a').get_attribute('title')
        titles.append(title)

    for element in start_rating_element:
        element = element.get_attribute("class").split()
        rating  = [c for c in element if c != 'star-rating'][0]
        star_rating.append(rating)



    for element in title_element:
        link = element.find_element(By.TAG_NAME, 'a').get_attribute('href')
        links.append(link)

    for _ in links:
        driver.get(_)
        try:
            description= driver.find_element(By.XPATH, "//div[@id='product_description']/following-sibling::p")
            descriptions.append(description.text)
        except NoSuchElementException:
            descriptions.append('No description found')    
        stock = driver.find_element(By.XPATH, "//p[@class='instock availability']")
        texto = stock.text
        match = re.search(r'\((\d+)', texto)
        if match:
            qtde_in_stocks.append(int(match.group(1)))

        lista_de_elementos = driver.find_elements(By.XPATH, "//ul[@class = 'breadcrumb']")
        
        for ul in lista_de_elementos:
            try:
                terceiro_li = ul.find_element(By.XPATH,"./li[3]")
                categories.append(terceiro_li.text)

            except:
                print("erro, elemento não encontrado")    

        




data = {
'titles':titles,
'star_rating' : star_rating,
'prices' : prices,
'descriptions' : descriptions,
'qtde_in_stocks' :qtde_in_stocks,
'images':images,
'categories':categories
}

df = pd.DataFrame(data)
print(len(titles), len(star_rating), len(prices), len(descriptions), len(qtde_in_stocks),len(images),len(categories))




df.to_csv('Livros.csv',encoding='utf-8-sig', index= False)




driver.quit()
















driver.quit()