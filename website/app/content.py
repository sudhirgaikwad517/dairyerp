"""
First content of the website. It is copied into the database on the first start; after that everything is
edited in the website admin panel, and this file is not read again.

Only facts the dairy can stand behind belong here: no licence numbers, test values, customer names or
reviews unless the dairy has given them.
"""

SETTINGS = {
    "business_name": "Akash Dairy Farm",
    "phone": "7666130611",
    "phone2": "",
    "whatsapp": "7666130611",
    "email": "sudhirgaikwad517@gmail.com",
    "address": "",
    "areas": "Pune, Mumbai, Navi Mumbai",
    "order_cutoff": "1 PM",
    "dispatch_time": "4 AM",
    "min_order": "",
    "fssai": "",
    "gstin": "",
    "app_link": "https://play.google.com/store/apps/details?id=in.akashdairyfarm.app",
    "portal_link": "https://app.akashdairyfarm.in/customer/",
    "google_maps": "",
    "instagram": "",
    "facebook": "",
    "home_title": "Bulk milk supplier in Pune & Mumbai | Akash Dairy Farm",
    "home_description": "Daily bulk supply of A2 cow milk, cow milk, protein milk and ghee for sweet shops, "
                        "hotels, cafes and dairy brands in Pune, Mumbai and Navi Mumbai.",
    "home_heading": "Bulk cow milk and ghee for businesses in Pune and Mumbai",
    "home_intro": "Akash Dairy Farm supplies A2 cow milk, cow milk, protein milk and ghee to sweet shops, hotels, "
                  "cafes and dairy brands. You order by 1 PM, our vehicles leave from 4 AM the next morning.",
    "about": """Akash Dairy Farm supplies milk and ghee to businesses in Pune, Mumbai and Navi Mumbai. We supply A2 cow milk from Gir cows, regular cow milk, protein milk and ghee.

We work only with businesses. That means daily quantities that change with your orders, rates agreed in advance, several delivery places under one account, and a monthly bill your accountant can check line by line.

## What we take care of

- **Daily delivery.** Vehicles leave from 4 AM on fixed routes.
- **Clear quantities.** The delivery person enters the quantity handed over at each place, and you see it in your app.
- **Quick correction.** If milk is short or spoiled, you report it with a photo. The approved amount is taken off your bill.
- **Simple billing.** One monthly bill with the litres and rate of every day.

## What we ask from you

A daily quantity we can plan for, the delivery place and the time you open. With that we can tell you straight away if your area is on one of our routes.""",
    # Search and analytics (filled in later by the dairy)
    "google_verification": "",
    "bing_verification": "",
    "ga_id": "",
}

PRODUCTS = [
    dict(slug="a2-cow-milk", name="A2 cow milk", drawing="pouch-green", active=True,
         summary="Milk from Gir cows, for brands and kitchens that sell A2 milk by name.",
         title="A2 cow milk bulk supplier in Pune & Mumbai",
         description="Bulk A2 cow milk from Gir cows for dairy brands, hotels and stores in Pune, Mumbai and Navi Mumbai. "
                     "Daily supply in 500 ml and 1 litre pouches.",
         answer="Akash Dairy Farm supplies A2 cow milk from Gir cows in bulk to businesses in Pune, Mumbai and Navi Mumbai. "
                "It is delivered daily and is meant for dairy brands, premium stores, cafes and hotels that offer A2 milk to their customers.",
         uses="Dairy brands with their own label\nPremium grocery and organic stores\nCafes and hotels with A2 milk on the menu\nMakers of curd, paneer and ghee",
         packs="500 ml pouch | Retail and home delivery brands\n1 litre pouch | Stores, cafes and kitchens\nLarger quantity | Tell us your daily litres",
         body="""## What A2 cow milk means

Cow milk contains a protein called beta-casein. It comes mainly in two forms, A1 and A2. Milk called "A2" comes from cows that produce only the A2 form. Indian breeds such as Gir are known for it, while many European breeds and crossbreeds give a mix of both.

## Before you put "A2" on your label

FSSAI's milk standards do not have a separate category for A2 milk. In August 2024 FSSAI asked businesses to remove A1 and A2 claims, and withdrew that advisory a few days later to consult further. If you sell under your own brand, check the current FSSAI position before you print your packs.

## What to ask any A2 supplier

- Which breed does the milk come from, and is it mixed with crossbred milk?
- Can you see a beta-casein (A1/A2) test report for the herd or the milk?
- What are the fat and SNF values on delivery, and how are they tested?

Ask us the same questions. We would rather answer them before the first delivery."""),
    dict(slug="cow-milk", name="Cow milk", drawing="pouch-blue", active=True,
         summary="Our everyday milk for tea, sweets, curd and paneer, in brand or plain pouches.",
         title="Bulk cow milk supplier in Pune & Mumbai",
         description="Wholesale cow milk for sweet shops, hotels, caterers and dairy brands in Pune, Mumbai and Navi Mumbai. "
                     "500 ml and 1 litre pouches, delivered daily.",
         answer="Akash Dairy Farm delivers cow milk in bulk every day to sweet shops, hotels, caterers and dairy brands in "
                "Pune, Mumbai and Navi Mumbai. It comes in 500 ml and 1 litre pouches, as a brand pouch or a plain pouch, and is billed per litre.",
         uses="Tea and coffee in hotels, canteens and offices\nSweet shops making pedha, barfi and rasgulla\nCurd, paneer and lassi\nBrands that deliver milk to homes",
         packs="Brand pouch, 500 ml or 1 litre | Printed pouch\nPlain pouch, 500 ml or 1 litre | No printing\nLarger quantity | Tell us your daily litres",
         body="""## Brand pouch or plain pouch

A **brand pouch** is printed. Choose it when the pouch itself goes to the final customer. A **plain pouch** has no print and suits kitchens, sweet makers and canteens, where the pouch is cut open and poured.

## What fat and SNF to expect

FSSAI's all-India minimum for cow milk is 3.2% fat and 8.3% SNF. The exact values change with the season and feed. If your recipe depends on a certain fat level, tell us, and we will confirm the current values with your quote.

## How it is billed

The rate is agreed per litre, whichever pouch size you take. Your monthly bill lists the litres of every day, so it can be matched against your own register."""),
    dict(slug="protein-milk", name="Protein milk", drawing="bottle", active=True,
         summary="Higher-protein milk for gyms, cafes and health food brands.",
         title="Protein milk B2B supplier in Pune & Mumbai",
         description="Bulk protein milk for gyms, cafes, health food brands and stores in Pune, Mumbai and Navi Mumbai. "
                     "Ask for the protein value, pack sizes and B2B rate.",
         answer="Akash Dairy Farm supplies protein milk to gyms, cafes, stores and health food brands in Pune, Mumbai and Navi Mumbai. "
                "Protein per 100 ml, pack size and shelf life are confirmed in writing with each quote.",
         uses="Gyms and fitness studios\nCafes making shakes and cold coffee\nHealth food and meal delivery brands\nCorporate canteens",
         packs="Pack size | Confirmed with your quote\nProtein per 100 ml | Confirmed with your quote\nShelf life | Confirmed with your quote",
         body="""## Where protein milk sells

Protein milk works best where people already pay for protein: a gym counter, a smoothie menu, a meal plan. Cafes use it in place of regular milk to make a shake richer in protein without adding powder.

## Compare on protein per 100 ml

Names on packs vary, so compare products by grams of protein per 100 ml, and by sugar. Regular cow milk has a little over 3 g of protein per 100 ml. Ask every supplier, including us, for the value on the label or a lab report.

## Start with a small batch

If you have not sold protein milk before, start with a trial quantity for a week or two. Tell us how many packs you expect to sell a day and we will suggest a starting order."""),
    dict(slug="ghee", name="Ghee", drawing="jar", active=True,
         summary="Cow ghee for sweet makers, restaurants, caterers and stores.",
         title="Bulk cow ghee supplier in Pune & Mumbai",
         description="Wholesale cow ghee for sweet shops, restaurants, caterers and stores in Pune, Mumbai and Navi Mumbai. "
                     "Ask for pack sizes, a sample and a B2B rate.",
         answer="Akash Dairy Farm supplies cow ghee in bulk to sweet shops, restaurants, caterers and stores in Pune, Mumbai and Navi Mumbai. "
                "Order it along with your daily milk or on its own.",
         uses="Sweet and farsan makers\nRestaurants and caterers\nGrocery and organic stores\nFestival and gifting orders",
         packs="Retail jars | Sizes confirmed with your quote\nBulk packs | For kitchens and sweet makers\nFestival orders | Book early for Ganpati and Diwali",
         body="""## How to judge ghee before you buy in bulk

- **Ask for the lab report.** Under FSSAI standards ghee must be at least 99.5% milk fat. The report also shows the RM value and free fatty acids.
- **Smell and grain.** Good ghee smells clean and sets with a grain at room temperature. Grain depends on how it was cooled, so it is a sign, not proof.
- **Try it in your recipe.** Make one batch of your own sweet or dal before you change supplier.

## Plan for the festivals

Demand for ghee rises before Ganpati, Navratri and Diwali. If you need more in those weeks, share the quantity a month ahead so the stock and rate can be fixed.

## Storage

Keep ghee closed, dry and away from sunlight, and always use a dry spoon. Water is what spoils it first."""),
]

SUPPLY = [
    dict(slug="sweet-shops", name="Sweet shops and mithai makers", active=True,
         summary="Milk for khoa, paneer and chhena, and ghee for the kadhai.",
         title="Milk and ghee supplier for sweet shops in Pune & Mumbai",
         description="Daily bulk cow milk and ghee for sweet shops and mithai makers in Pune, Mumbai and Navi Mumbai. Steady quantity, per litre rate, monthly bill.",
         answer="Sweet shops in Pune, Mumbai and Navi Mumbai can get daily cow milk and bulk ghee from Akash Dairy Farm on one account. "
                "Change the quantity every day until 1 PM and pay against one monthly bill.",
         body="""## What matters for mithai

Yield decides your cost. Two kinds of milk at the same rate can give different amounts of khoa or paneer, because the solids (fat and SNF) are different. So compare suppliers by the khoa you get from 10 litres, not only by the rate per litre.

## A simple yield test

1. Take 10 litres from each supplier on the same day.
2. Make khoa or paneer the way you always do.
3. Weigh the result and divide the milk cost by the weight.

The supplier with the lowest cost per kilo of khoa is the cheaper one.

## Festival weeks

Orders before Raksha Bandhan, Ganpati and Diwali can be several times a normal day. Share your expected litres in advance so vehicles and milk can be planned."""),
    dict(slug="hotels-cafes", name="Hotels, restaurants and cafes", active=True,
         summary="Milk that reaches the kitchen before the first cup of tea.",
         title="Milk supplier for hotels & cafes in Pune & Mumbai",
         description="Early morning bulk milk delivery for hotels, restaurants, cafes and canteens in Pune, Mumbai and Navi Mumbai. One account, many outlets.",
         answer="Akash Dairy Farm delivers cow milk, A2 cow milk and protein milk to hotels, restaurants, cafes and canteens in "
                "Pune, Mumbai and Navi Mumbai. Vehicles leave from 4 AM, and one account can cover several outlets.",
         body="""## One account, several outlets

Add each outlet as a delivery place and choose how much milk goes where. Each outlet gets its own delivery, and head office gets one bill.

## Order what you will use

Weekday and weekend use is rarely the same. You can set a different quantity for each of the next 14 days and change it until 1 PM the day before.

## If something is wrong

Take a photo from the app the same day and send it. Once approved, the amount is taken off your bill. There is no need to call and follow up."""),
    dict(slug="dairy-brands", name="Dairy brands and home delivery", active=True,
         summary="Packed milk for brands that deliver to homes, with place-wise dispatch.",
         title="B2B milk supply for dairy brands in Pune & Mumbai",
         description="Packed cow milk and A2 cow milk for dairy brands and home delivery businesses in Pune, Mumbai and Navi Mumbai. Brand or plain pouches, several drop points.",
         answer="Akash Dairy Farm supplies packed cow milk and A2 cow milk to dairy brands and home delivery businesses in Pune, Mumbai and Navi Mumbai. "
                "Milk comes in 500 ml and 1 litre pouches and can be dropped at several points every morning.",
         body="""## Drop points near your riders

Give us the places where your riders start. You choose how many 500 ml and 1 litre pouches go to each place, and each one is dispatched separately.

## Quantities that follow your subscriptions

Home delivery orders change daily with holidays and pauses. Send the final count by 1 PM and the next morning's load matches it.

## Your own label

If you want your own printed pouch, ask about the print minimum and lead time. Your pack must carry your own FSSAI details and the marketed-by line, so keep your licence ready."""),
    dict(slug="pune-mumbai", name="Pune and Mumbai", active=True,
         summary="Where we deliver, and how to check your area.",
         title="Milk supplier in Pune and Mumbai for businesses",
         description="B2B milk supply in Pune, Mumbai and Navi Mumbai for hotels, sweet shops and dairy brands. Check if your area is on a delivery route.",
         answer="Akash Dairy Farm delivers milk to businesses in Pune, Mumbai and Navi Mumbai. "
                "Send your location and daily litres, and we will tell you if your area is on a route.",
         body="""## How routes work

Each vehicle follows a fixed route that starts from 4 AM. New places are easiest to add near a route that already runs. For a place further away, the daily quantity decides if a new stop makes sense.

## What to send us

- The shop or kitchen location (a map pin is best)
- Litres needed per day
- The time someone is there to receive the milk

## Outside these areas?

Ask anyway. Enough litres in one direction can start a new route."""),
]

GUIDES = [
    dict(slug="how-to-choose-bulk-milk-supplier", name="How to choose a bulk milk supplier", active=True,
         summary="Seven checks to make before you move your daily milk to a new supplier.",
         title="How to choose a bulk milk supplier: 7 checks",
         description="A short checklist for hotels, sweet shops and dairy brands choosing a bulk milk supplier in India: licence, fat and SNF, timing, shortages, billing.",
         answer="Choose a bulk milk supplier on seven points: FSSAI licence, fat and SNF on delivery, delivery time, how shortages are handled, "
                "how orders are changed, clear billing, and a one-week trial before you commit.",
         body="""## 1. FSSAI licence
Ask for the licence or registration number and look it up on FSSAI's FoSCoS website. It must be valid and cover milk.

## 2. Fat and SNF
For cow milk the all-India minimum is 3.2% fat and 8.3% SNF. Ask for the values of the milk you will really get, and test a sample yourself now and then.

## 3. Delivery time
Milk that comes after your kitchen opens is of little use. Ask what time the vehicle leaves and how many stops come before yours.

## 4. Temperature on arrival
Fresh milk must be kept cold. Check it with a thermometer when it arrives, and put it in the chiller straight away.

## 5. Short or spoiled milk
It will happen at some point. Ask how you report it, by when, and how the money comes back to you.

## 6. Changing the order
Ask for the cut-off time. A later cut-off means less waste for you.

## 7. Billing
The bill should show every day's litres and rate. If it shows only a monthly total, you cannot check it.

## Then do a trial
Run one week alongside your present supplier. Compare delivery time, quantity and yield, and then decide."""),
    dict(slug="a2-milk-vs-cow-milk-for-business", name="A2 cow milk or regular cow milk: which should a business buy?", active=True,
         summary="When the higher rate of A2 milk pays off, and when it does not.",
         title="A2 cow milk vs regular cow milk for businesses",
         description="A2 or regular cow milk for a hotel, sweet shop or dairy brand? Compare cost, labelling and use, and see when A2 milk is worth it.",
         answer="Buy A2 cow milk if your customers ask for it by name and pay more for it, such as premium home delivery or an organic store. "
                "For tea, sweets and cooking, regular cow milk does the same job at a lower cost.",
         body="""## The difference

Both are cow milk. A2 milk comes from cows that produce only the A2 form of the protein beta-casein, such as Gir. Regular cow milk usually has both A1 and A2. Fat, SNF and taste depend more on feed, season and breed than on the A2 label.

## Which one fits

| Your business | Better choice | Why |
|---|---|---|
| Tea, coffee, canteen | Cow milk | Customers do not pay extra |
| Sweets, khoa, paneer | Cow milk | Solids decide the yield |
| Premium home delivery | A2 cow milk | Customers ask for it |
| Organic or health store | A2 cow milk | It sells by name |

## About health claims

Some people say they find A2 milk easier to digest. Research is still limited, so do not promise health benefits on your menu or label. A2 milk also contains lactose and milk protein, so it is not safe for people with a milk allergy.

## Labelling

FSSAI has no separate standard for A2 milk. It issued an advisory against A1 and A2 claims in August 2024 and withdrew it within days. Check the current position before you print packs."""),
    dict(slug="how-much-milk-for-khoa-paneer", name="How much milk do you need for 1 kg of khoa or paneer?", active=True,
         summary="Working figures for cow milk, and how to find your own.",
         title="Milk needed for 1 kg khoa or paneer (cow milk)",
         description="About how many litres of cow milk make 1 kg of khoa or paneer, why it changes, and how to work out your own yield and cost.",
         answer="As a working figure, 1 kg of khoa needs about 5.5 litres of cow milk, and 1 kg of paneer needs about 6.5 litres. "
                "The exact quantity depends on the fat and SNF of the milk and on how much moisture you leave in.",
         body="""## Working figures for cow milk

| Product | Cow milk for 1 kg |
|---|---|
| Khoa | about 5.5 litres |
| Paneer | about 6.5 litres |
| Curd | about 1 litre |

Use these to plan your first order. After a few batches, replace them with your own numbers.

## Why the number changes

- **Milk solids.** More fat and SNF means more khoa or paneer from the same litres.
- **Moisture.** Soft paneer holds more water, so it needs less milk per kilo than firm paneer.
- **Process.** Milk that sticks to the kadhai or solids lost in whey lower the yield.

## Find your own figure

Weigh what you get from a fixed quantity, say 20 litres, on three different days. Divide the litres by the kilos and take the average. Multiply it by your milk rate to get the milk cost of one kilo."""),
]

FAQS = [
    ("What products does Akash Dairy Farm supply?", "A2 cow milk, cow milk, protein milk and ghee. We supply businesses, not single households."),
    ("Which areas do you deliver to?", "Pune, Mumbai and Navi Mumbai. Send us your location and we will check if it is on a delivery route."),
    ("What is the bulk milk rate?", "The rate depends on the product, your daily litres and the delivery place. Send an enquiry with these three details to get a rate. It is fixed per litre, whichever pouch size you take."),
    ("What time does the milk arrive?", "Our vehicles leave from 4 AM. Your exact time depends on where you are on the route, and we tell you before you start."),
    ("Can I change my daily quantity?", "Yes. You can change or cancel an order in the app until 1 PM the day before. You can also plan the next 14 days at once."),
    ("Can you deliver to more than one outlet?", "Yes. Add each outlet as a delivery place and choose the quantity for each. You get one account and one bill."),
    ("What happens if milk is short or spoiled?", "Report it in the app with a photo. After it is checked and approved, the amount is reduced from your bill."),
    ("How do I pay?", "You get a monthly bill with the litres and rate of each day. You can pay by UPI or bank transfer and send the payment screenshot from the app."),
]
