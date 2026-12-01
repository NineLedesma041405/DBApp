from flask import Flask, render_template, url_for, request, flash, redirect, session
from datetime import datetime, timedelta
import calendar
import mysql.connector
from src.connector import get_connection 
from src.movie.routes import movie_bp
from src.payment.routes import payment_bp
from src.ticket.routes import ticket_bp

app = Flask(__name__, template_folder='ui')
app.secret_key = 'hello'
app.register_blueprint(movie_bp)
app.register_blueprint(payment_bp)
app.register_blueprint(ticket_bp)

# ADMIN CREDENTIALS

ADMIN_EMAIL_ADDRESS = 'admin@gmail.com'
ADMIN_MOBILE_NUMBER = '09999999999'

@app.route('/', methods=['POST', 'GET'])
def signup():
	'''Displays the signup page and processes the signup form.'''

	if request.method == 'POST':
		signupAccount()
		return redirect(url_for('signup'))

	return render_template('signup.html')

@app.route('/login', methods=['POST', 'GET'])
def login():
	'''Displays the login page and processes the login form.'''

	# If the admin logs in, redirect them to the customer module

	if request.method == 'POST':
		email_address = request.form['email_address']
		mobile_number = request.form['mobile_number']

		if email_address == ADMIN_EMAIL_ADDRESS and mobile_number == ADMIN_MOBILE_NUMBER:
			session['email_address'] = email_address
			session['mobile_number'] = mobile_number
			return redirect(url_for('customerModule'))

		return loginAccount()
	
	session.pop('email_address', None)
	session.pop('mobile_number', None)
	session.pop('customer_id', None)
	return render_template('login.html')

@app.route('/customerModule', methods=['POST', 'GET'])
def customerModule():
	'''Displays the customer module.'''

	if 'email_address' in session and 'mobile_number' in session:
		db = get_connection()
		cursor = db.cursor()

		try:
			# Display all customer records in the customer table

			cursor.execute('SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer')
			customers = cursor.fetchall()

			search_query = ''
			filters = ''
			customerBtnFlag = False
			updateFlag = False
			customer = None

			if request.method == 'POST':

				# Display filtered customer records

				if 'search_query' in request.form:
					search_query = request.form['search_query']
					filters = request.form['filters']

					if search_query.isdigit() and filters == 'customer_id':
						cursor.execute('SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer WHERE customer_id=%s', (search_query,))
						customers = cursor.fetchall()
					elif search_query and filters == 'first_name':
						cursor.execute('SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer WHERE first_name LIKE %s', (search_query + '%',))
						customers = cursor.fetchall()
					elif search_query and filters == 'last_name':
						cursor.execute('SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer WHERE last_name LIKE %s', (search_query + '%',))
						customers = cursor.fetchall()
					elif search_query and filters == 'email_address':
						cursor.execute('SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer WHERE email_address LIKE %s', (search_query + '%',))
						customers = cursor.fetchall()
					elif search_query and filters == 'mobile_number':
						cursor.execute('SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer WHERE mobile_number LIKE %s', (search_query + '%',))
						customers = cursor.fetchall()
					elif search_query.isdigit() and filters == 'age':
						cursor.execute('SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer WHERE age BETWEEN %s AND %s', ('1', search_query))
						customers = cursor.fetchall()

				# Add a customer record

				elif 'addCustomerBtn' in request.form:
					customerBtnFlag = True
				elif 'submitCustomerBtn' in request.form:
					signupAccount()
					return redirect(url_for('customerModule'))

				# Delete a customer record

				elif 'deleteBtn' in request.form:
					customer_id = request.form['deleteBtn']
					cursor.execute('DELETE FROM customer WHERE customer_id=%s', (customer_id,))
					db.commit()
					return redirect(url_for('customerModule'))

				# Update a customer record

				elif 'updateBtn' in request.form:
					customer_id = request.form['updateBtn']
					cursor.execute('SELECT customer_id, first_name, last_name, email_address, mobile_number, age FROM customer WHERE customer_id=%s', (customer_id,))
					customer = cursor.fetchone()
					updateFlag = True
				elif 'submitUpdateBtn' in request.form:
					customer_id = request.form['submitUpdateBtn']
					first_name = request.form['first_name']
					last_name = request.form['last_name']
					email_address = request.form['email_address']
					mobile_number = request.form['mobile_number']
					age = request.form['age']

					cursor.execute('UPDATE customer SET first_name=%s, last_name=%s, email_address=%s, mobile_number=%s, age=%s WHERE customer_id=%s', (first_name, last_name, email_address, mobile_number, age, customer_id))
					db.commit()
					flash('Successfully updated record', 'info')
					return redirect(url_for('customerModule'))

				# Redirect to the Customer Module

				elif 'customerViewBtn' in request.form:
					return redirect(url_for('customerModule'))

				# Redirect to the Payment Module

				# Redirect to the Ticket Module

				elif 'ticketViewBtn' in request.form:
					return redirect(url_for('ticket.ticket_list'))

				# Redirect to the Screening Module

				elif 'screeningViewBtn' in request.form:
					return redirect(url_for('movie.movie_list'))

				# Redirect to the Report Module

				elif 'reportViewBtn' in request.form:
					return redirect(url_for('reportModule'))

			return render_template('customerModule.html', customers=customers, search_query=search_query, filters=filters, customerBtnFlag=customerBtnFlag, updateFlag=updateFlag, customer=customer)
		except mysql.connector.IntegrityError as e:
			flash('Email or number already exists', 'error')
			return redirect(url_for('customerModule'))
		except mysql.connector.Error as e:
			flash('Something went wrong', 'error')
			return redirect(url_for('customerModule'))
		finally:
			cursor.close()
			db.close()
	
	return redirect(url_for('login'))

@app.route('/reportModule', methods=['POST', 'GET'])
def reportModule():
	'''Displays the report module.'''

	if 'email_address' in session and 'mobile_number' in session:
		db = get_connection()
		cursor = db.cursor()

		movies = []

		try:
			if request.method == 'POST':

			# Generate the Weekly Report

				if 'weeklyGenerateBtn' in request.form:
					weekStartingDate = request.form['weekStartingDate']
					weekEndingDate = (datetime.strptime(weekStartingDate, '%Y-%m-%d').date() + timedelta(days=6)).strftime('%Y-%m-%d')

					cursor.execute(
						'''
						SELECT
							m.movie_id, 
							m.title,
							COUNT(DISTINCT m.screening_id) AS number_of_screenings,
							COUNT(p.payment_id) AS total_seats_sold,
							(
								SELECT SUM(seating_capacity)
								FROM movierecordmanagement
								WHERE screening_date BETWEEN %s AND %s
									AND movie_id = m.movie_id
							) AS total_seating_capacity,
							ROUND (
								COUNT(p.payment_id) / 	
								(
									SELECT SUM(seating_capacity)
									FROM movierecordmanagement
									WHERE screening_date BETWEEN %s AND %s
										AND movie_id = m.movie_id
								) * 100, 2
							) AS occupancy_rate,
							COALESCE(SUM(p.amount), 0) AS total_revenue
						FROM movierecordmanagement m
						LEFT JOIN ticket t
							ON m.screening_id = t.screening_id
						LEFT JOIN payment p 
							ON p.payment_id = t.payment_id 
								AND p.ticket_paid = 'Paid'
						WHERE m.screening_date BETWEEN %s AND %s
						GROUP BY m.movie_id, m.title
						ORDER BY m.title
						''', (weekStartingDate, weekEndingDate,
							  weekStartingDate, weekEndingDate,
							  weekStartingDate, weekEndingDate))

					movies = cursor.fetchall()

				# Generate Monthly Report

				elif 'monthlyGenerateBtn' in request.form:
					monthAndYear = request.form['monthAndYear']
					startDate = datetime.strptime(monthAndYear, "%Y-%m").date()
					numDays = calendar.monthrange(startDate.year, startDate.month)[1] - 1
					endDate = startDate + timedelta(days=numDays)
					monthStartingDate = startDate.strftime('%Y-%m-%d')
					monthEndingDate = endDate.strftime('%Y-%m-%d')

					cursor.execute(
						'''
						SELECT
							m.movie_id, 
							m.title,
							COUNT(DISTINCT m.screening_id) AS number_of_screenings,
							COUNT(p.payment_id) AS total_seats_sold,
							(
								SELECT SUM(seating_capacity)
								FROM movierecordmanagement
								WHERE screening_date BETWEEN %s AND %s
									AND movie_id = m.movie_id
							) AS total_seating_capacity,
							ROUND (
								COUNT(p.payment_id) / 	
								(
									SELECT SUM(seating_capacity)
									FROM movierecordmanagement
									WHERE screening_date BETWEEN %s AND %s
										AND movie_id = m.movie_id
								) * 100, 2
							) AS occupancy_rate,
							COALESCE(SUM(p.amount), 0) AS total_revenue
						FROM movierecordmanagement m
						LEFT JOIN ticket t
							ON m.screening_id = t.screening_id
						LEFT JOIN payment p 
							ON p.payment_id = t.payment_id 
								AND p.ticket_paid = 'Paid'
						WHERE m.screening_date BETWEEN %s AND %s
						GROUP BY m.movie_id, m.title
						ORDER BY m.title
						''', (monthStartingDate, monthEndingDate,
							  monthStartingDate, monthEndingDate,
							  monthStartingDate, monthEndingDate))

					movies = cursor.fetchall()

				# Redirect to the Customer Module

				elif 'customerViewBtn' in request.form:
					return redirect(url_for('customerModule'))

				# Redirect to the Payment Module

				# Redirect to the Ticket Module

				elif 'ticketViewBtn' in request.form:
					return redirect(url_for('ticket.ticket_list'))

				# Redirect to the Screening Module

				elif 'screeningViewBtn' in request.form:
					return redirect(url_for('movie.movie_list'))

				# Redirect to the Report Module

				elif 'reportViewBtn' in request.form:
					return redirect(url_for('reportModule'))

			return render_template('reportModule.html', movies=movies)
		except mysql.connector.Error as e:
			flash('Something went wrong', 'error')
			return redirect(url_for('customerModule'))
		finally:
			cursor.close()
			db.close()

	return redirect(url_for('login'))

def signupAccount():
	'''Registers a new account.'''

	db = get_connection()
	cursor = db.cursor()

	try:
		# Get the user input for all fields 

		first_name = request.form['first_name']
		last_name = request.form['last_name']
		email_address = request.form['email_address']
		mobile_number = request.form['mobile_number']
		age = request.form['age']

		# Query a customer record using the inputted email and number

		cursor.execute('SELECT customer_id FROM customer WHERE email_address=%s OR mobile_number=%s', (email_address, mobile_number))
		row = cursor.fetchone()

		# Check if the account already exists 
		# If the account does not exist yet, insert it into the database, otherwise, flash an error message

		if not row:
			cursor.execute('INSERT INTO customer(first_name, last_name, email_address, mobile_number, age) VALUES(%s, %s, %s, %s, %s)', (first_name, last_name, email_address, mobile_number, age))
			db.commit()
			flash('Successfully registered account', 'info')
		else:
			flash('Email or number already exists', 'error')
	except mysql.connector.IntegrityError as e:
		flash('Email or number already exists', 'error')
	finally:
		cursor.close()
		db.close()

def loginAccount():
	'''Logs in an account.'''

	db = get_connection()
	cursor = db.cursor()

	try:
		# Get the user input for the email and number fields

		email_address = request.form['email_address']
		mobile_number = request.form['mobile_number']

		# Query a customer record using the inputted email and number

		cursor.execute('SELECT customer_id FROM customer WHERE email_address=%s AND mobile_number=%s', (email_address, mobile_number))
		row = cursor.fetchone()

		# If the account already exists, route it to the movie selection page, otherwise, flash an error message

		if row:
			session['customer_id'] = row[0]

			# Redirect to view for customers
			return redirect(url_for('login')) # temporary redirect
		else:
			flash('Account does not exist', 'error')
			return redirect(url_for('login'))
	except mysql.connector.Error as e:
		flash('Account does not exist', 'error')
		return redirect(url_for('login'))
	finally:
		cursor.close()
		db.close()

if __name__ == '__main__':
	app.run(debug=True)
