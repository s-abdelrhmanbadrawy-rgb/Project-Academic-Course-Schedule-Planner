## Step 1: Install requirements 
create a virtual environment, activate it , 
then install the libraries listed in requirements.txt
```
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
```

## Step 2: Configure the environment
Make a copy the example environment file to .env, then open it and fill in the values.
```
copy .env.example .env
```

## Step 3: Create and intialize the database
change directory to the src ,create tables and load the app data
```
cd src
py init_db.py
py seed_data.py
cd ..
```

## Step 4: Run the app
From main project folder, start the server and copy the link to th browser 
```
py src/app.py
```
Then open http://127.0.0.1:5000