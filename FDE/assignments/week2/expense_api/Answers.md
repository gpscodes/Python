# Row 7 has no employee. Pydantic accepts it and the chef marks it INVALID. Why is that split between the form and the chef?
Pydantic checks whether incoming data has the right shape and data types to exist in the system. A missing employee name(NULL) is still structurally valid data that needs to be recorded and tracked rather than omitting it.

# If the company moved from PostgreSQL to another database next month, which files would change and which would stay the same?
Requires No Change : models.py, service.py, main.py, load_csv.py
Requires Change : database.py, repository.py, seed_db.py, .env file

# Why do we write  WHERE id = %s  with a tuple, instead of putting the id inside the SQL string with an f-string?
When you pass parameters separately as a tuple the driver sends the SQL command and the user data separately. The database treats the value strictly as data, never as executable SQL code. so vulnerable input (like 1 OR 1=1) cannot alter the query's structure.