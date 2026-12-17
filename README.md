# 🥋 Karachi Judo Academy Manager

A desktop application designed to simplify fee management, payment tracking and athlete performance monitoring for a Judo academy in Pakistan.

Built using **Python, Tkinter and SQLite**, with local workflows and payment methods such as Easypaisa and JazzCash in mind.

## 📌 Project Overview

Managing a sports academy involves more than just training athletes. Administrators also need to calculate fees, record payments, follow up on outstanding balances and monitor athlete information.

I developed the Karachi Judo Academy Manager to bring these activities together in one application. The goal was to make everyday academy administration more organised, efficient and easier to manage.

## ✨ Key Features

### 💰 Fee Management
- Automated monthly fee calculations.
- Sibling and scholarship discounts.
- Tracking of billed fees and outstanding balances.

### 💳 Payment Management
- Record payments made through Cash, Easypaisa, JazzCash and bank transfers.
- Track payment records and overdue fees.
- View payment and collection information.

### 📲 WhatsApp Fee Reminders
- Convenient WhatsApp reminder functionality to help with fee follow-ups.

### 📊 Financial Dashboard
- View total billed and collected amounts.
- Monitor collection rates.
- Visualise financial information through charts.

### 📈 Insights and Forecasting
- Estimate next-month revenue using moving averages and trend analysis.
- Identify athlete weight trends that may indicate a possible competition weight-category issue.

*The forecasting uses classical statistical methods rather than machine learning.*

### 🧾 Reports and Records
- Generate printable invoices.
- Export relevant records to CSV.
- Store application data using SQLite.

### 🧪 Automated Testing
- Includes an automated test suite with 21 tests.

## 🖥️ Application Screenshots

### Dashboard
![Application Dashboard](dashboard.png)

### Fee Management
![Fee Management](billing.png)

### Payment Management
![Payment Management](payments.png)

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Tkinter | Desktop graphical user interface |
| SQLite | Local database storage |
| SQL | Database operations |
| Data visualisation | Financial charts |
| Statistical analysis | Revenue forecasting and trend analysis |
| Automated testing | Testing application functionality |

## 📂 Project Structure

```text
karachi-judo-academy-manager/
│
├── app.py          # Application entry point
├── core.py         # Core application logic
├── config.py       # Configuration
├── storage.py      # Data storage operations
├── charts.py       # Charts and visualisation
├── insights.py     # Forecasting and insights
├── invoice.py      # Invoice functionality
├── tests.py        # Automated tests
│
├── assets/         # Application assets
├── docs/           # Project documentation
│
├── dashboard.png   # Dashboard screenshot
├── billing.png     # Billing screenshot
├── payments.png    # Payments screenshot
│
├── .gitignore
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/atashfeen02-cell/karachi-judo-academy-manager.git
```

### 2. Open the project folder

```bash
cd karachi-judo-academy-manager
```

### 3. Run the application

```bash
python app.py
```

Make sure Python is installed on your computer. Tkinter must also be available in your Python installation.

## 🧪 Running the Tests

To run the automated test suite:

```bash
python tests.py
```

## 🎯 What I Learned

Building this project helped me develop practical experience in:

- Designing desktop applications using Python and Tkinter.
- Organising application logic into separate modules.
- Working with SQLite databases and SQL operations.
- Implementing fee calculations and payment tracking.
- Applying statistical methods to analyse and forecast data.
- Writing automated tests to check application behaviour.
- Developing software around practical user and business needs.

One of my key learning experiences was understanding that software development is not only about writing code. It is also about identifying a real-world problem and designing a solution that makes everyday tasks easier.

## 🚀 Future Improvements

Possible future enhancements include:

- Improved reporting and analytics.
- Additional athlete performance insights.
- Enhanced user access and security controls.
- Further improvements to the application interface.

## 👩‍💻 Developer

Tashfeen Ali

Student Developer | HND Computing

Interested in Python, Software Development, Computer Science and Artificial Intelligence.

## 🔗 Project Repository

[View Karachi Judo Academy Manager on GitHub](https://github.com/atashfeen02-cell/karachi-judo-academy-manager)
