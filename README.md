# 🐂 Bull & Bear – AI Stock Market Analyzer

**An AI-powered Indian Stock Market Analysis Platform using Multi-Agent AI, Machine Learning and Technical Analysis.**

Bull & Bear is an educational stock market analysis application that uses two AI agents to debate the positive and negative perspectives of an Indian stock. A third AI agent, called the Judge, evaluates both arguments and delivers a verdict based on the available market evidence.

A Random Forest machine learning model independently classifies the market condition, providing an additional analytical perspective.

The application combines AI reasoning, machine learning, historical stock data and interactive visualizations in one dashboard.




\


> **Disclaimer:** This project is developed for educational and demonstration purposes only. It does not provide financial or investment advice. AI-generated analysis and machine learning predictions are not guaranteed to be accurate.

---

## ✨ Key Features

### 1. Multi-Agent AI Debate

Three specialized AI agents work together:

- **Bull Agent:** Builds the positive case for a stock using available market evidence.
- **Bear Agent:** Identifies negative factors, risks and weaknesses.
- **Judge Agent:** Evaluates both arguments and determines which side presents the stronger evidence-based case.

Both Bull and Bear agents receive the same market evidence and generate their arguments independently.

### 2. Machine Learning Market Classification

A Random Forest Classifier analyses historical technical indicators and classifies the market into three categories:

- BULLISH
- BEARISH
- NEUTRAL

The model also provides tree-vote distributions and evaluation metrics.

### 3. Stock Market Data

- Search popular Indian NSE-listed companies.
- Enter other supported stock symbols manually.
- Fetch historical stock prices and company information using Yahoo Finance.
- Select different historical periods.

### 4. Technical Analysis

The application calculates:

- RSI (14)
- MACD
- MACD Signal Line
- Simple Moving Average (SMA 20)
- Simple Moving Average (SMA 50)
- Exponential Moving Average (EMA 20)
- 1-day Return
- 20-day Return
- Relative Volume

### 5. Interactive Dashboard

Built with Streamlit and Plotly.

- Interactive candlestick charts.
- Moving average overlays.
- Volume visualization.
- Technical indicator charts.
- ML classification and evaluation metrics.
- Bull vs Bear debate presentation.
- Judge verdict and explanation.
- Downloadable debate report.

---

## 🧠 How It Works

The project follows a structured analysis pipeline.


                 USER INPUT
                     |
              Stock Symbol
                     |
                     ▼
          YAHOO FINANCE DATA
          Price + Company Info
                     |
                     ▼
          TECHNICAL INDICATORS
                     |
             ┌───────┴────────┐
             |                |
             ▼                ▼
       RANDOM FOREST      AI DEBATE
       CLASSIFIER             |
             |          ┌─────┴─────┐
             |          |           |
             ▼          ▼           ▼
       ML CLASSIFICATION BULL       BEAR
          + METRICS    AGENT       AGENT
             |          |           |
             |          └─────┬─────┘
             |                |
             └────────┐       ▼
                      │   JUDGE AGENT
                      │       |
                      ▼       ▼
                  STREAMLIT DASHBOARD
                  COMPLETE ANALYSIS


### Agent Responsibilities

| Agent       | Responsibility                                        |
| ----------- | ----------------------------------------------------- |
| Bull Agent  | Presents positive arguments and growth opportunities. |
| Bear Agent  | Presents negative arguments and potential risks.      |
| Judge Agent | Compares both arguments and produces a verdict.       |

The Judge can return one of four verdicts:

- `BULL WINS`
- `BEAR WINS`
- `DRAW`
- `INSUFFICIENT EVIDENCE`

The Judge evaluates argument quality and supporting evidence rather than simply counting the number of positive or negative points.

---

## 🤖 ML Classification vs AI Judge Verdict

The machine learning model and AI Judge perform different tasks.

They can produce different conclusions without necessarily indicating a software error.

| ML Model                                  | AI Judge                                                     |
| ----------------------------------------- | ------------------------------------------------------------ |
| Classifies the market condition.          | Evaluates the strength of the arguments.                     |
| Uses a Random Forest Classifier.          | Uses Google Gemini AI.                                       |
| Predicts a five-trading-day market label. | Determines which argument is better supported.               |
| Outputs BULLISH, BEARISH or NEUTRAL.      | Outputs BULL WINS, BEAR WINS, DRAW or INSUFFICIENT EVIDENCE. |

For example, the ML model may classify a stock as BULLISH while the Judge declares BEAR WINS because the Bear Agent presented stronger supporting evidence.

---

## 📊 Machine Learning Methodology

The project uses a Random Forest Classifier from Scikit-learn.

### Target Variable

The model classifies market conditions using the return over the next five trading days.

| Future Return       | Classification |
| ------------------- | -------------- |
| Above +1%           | BULLISH        |
| Below -1%           | BEARISH        |
| Between -1% and +1% | NEUTRAL        |

### Input Features

The model uses the following nine technical indicators:

1. RSI (14)
2. MACD
3. MACD Signal
4. SMA 20
5. SMA 50
6. EMA 20
7. 1-day Return
8. 20-day Return
9. Relative Volume

### Model Configuration

- Algorithm: Random Forest Classifier
- Number of estimators: 200
- Maximum depth: 5
- Minimum samples per leaf: 5
- Class weighting: Balanced
- Random state: 42

### Training and Evaluation

The model uses a chronological train-test split:

- 80% older observations for training.
- 20% newer observations for testing.
- The final five training rows are removed to prevent training labels from extending into the test period.

The model is evaluated using:

- Accuracy
- Baseline Accuracy
- Precision
- Recall
- F1-score
- Confusion Matrix

**Important:** The model's tree-vote percentages are not calibrated real-world probabilities. Its performance depends on the stock, available historical data and market conditions.

---

## 🛠️ Technology Stack

| Technology       | Purpose                          |
| ---------------- | -------------------------------- |
| Python 3.13      | Core programming language        |
| Google Gemini    | AI agents and reasoning          |
| Google GenAI SDK | Gemini API integration           |
| Random Forest    | Machine learning classification  |
| Scikit-learn     | Model training and evaluation    |
| Pandas           | Data manipulation                |
| NumPy            | Numerical computations           |
| yfinance         | Historical stock market data     |
| ta               | Technical indicator calculations |
| Joblib           | Model serialization              |
| Streamlit        | Interactive web application      |
| Plotly           | Interactive charts               |
| python-dotenv    | Environment variable management  |

---

## 📁 Project Structure


Bull_and_Bear/
│
├── .streamlit/
│   └── config.toml
│
├── agents/
│   ├── bull_agent.py
│   ├── bear_agent.py
│   └── judge_agent.py
│
├── analysis/
│   ├── indicators.py
│   └── ml_model.py
│
├── app.py
├── debate_manager.py
├── stock_data.py
├── config.py
│
├── gemini testing/
│   ├── test_gemini_simple.py
│   └── test_gemini.py
│
├── requirements.txt
├── .gitignore
└── README.md



### Main Components

| File                     | Description                                            |
| ------------------------ | ------------------------------------------------------ |
| `app.py`                 | Main Streamlit dashboard.                              |
| `config.py`              | Gemini API configuration and response handling.        |
| `stock_data.py`          | Fetches historical stock data and company information. |
| `debate_manager.py`      | Coordinates the complete stock analysis pipeline.      |
| `agents/bull_agent.py`   | Implements the Bull Agent.                             |
| `agents/bear_agent.py`   | Implements the Bear Agent.                             |
| `agents/judge_agent.py`  | Implements the Judge Agent.                            |
| `analysis/indicators.py` | Calculates technical indicators.                       |
| `analysis/ml_model.py`   | Trains, evaluates and uses the Random Forest model.    |

---

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.13
- Internet connection
- Google Gemini API key

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

Navigate to the project directory:

```bash
cd Bull_and_Bear
```

### Step 2: Create a Virtual Environment

```bash
py -3.13 -m venv venv
```

Activate it on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, use Command Prompt:

```cmd
venv\Scripts\activate.bat
```

### Step 3: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 4: Configure the Gemini API Key

Get an API key from:

[Google AI Studio – API Keys](https://aistudio.google.com/apikey)

Create a `.env` file in the root project directory.

Add:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

Replace the placeholder with your actual API key.

**Security Notice:** Never upload your `.env` file or share your API key publicly. The `.env` file is excluded through `.gitignore`.

### Step 5: Run the Application

```bash
python -m streamlit run app.py
```

The application will open in your default browser.

---

## 🚀 How to Use

1. Open the Bull & Bear dashboard.
2. Select a popular Indian company or manually enter a supported stock ticker.
3. Choose the historical analysis period.
4. Click **Analyze Stock**.
5. Explore company information and historical price charts.
6. Review technical indicators and ML classification.
7. Read the Bull Agent's arguments.
8. Read the Bear Agent's arguments.
9. Explore the Judge Agent's final verdict.
10. Download the debate report if required.

### Example Stock Symbols

| Company                   | Yahoo Finance Symbol |
| ------------------------- | -------------------- |
| Reliance Industries       | `RELIANCE.NS`        |
| Tata Consultancy Services | `TCS.NS`             |
| HDFC Bank                 | `HDFCBANK.NS`        |
| ICICI Bank                | `ICICIBANK.NS`       |
| Infosys                   | `INFY.NS`            |
| State Bank of India       | `SBIN.NS`            |
| Wipro                     | `WIPRO.NS`           |
| ITC                       | `ITC.NS`             |
| Tata Steel                | `TATASTEEL.NS`       |
| Sun Pharma                | `SUNPHARMA.NS`       |

The directory is not an exhaustive list. Other valid Yahoo Finance ticker symbols can be entered manually.

---

## 🧪 Testing

The development process included testing of individual components and the integrated analysis pipeline.

| Component            | Testing                                        |
| -------------------- | ---------------------------------------------- |
| Gemini API           | Connection and response generation             |
| Bull Agent           | Independent agent execution                    |
| Bear Agent           | Independent agent execution                    |
| Debate Manager       | Both agents receiving shared evidence          |
| Judge Agent          | Verdict extraction and validation              |
| Stock Data Engine    | Real Yahoo Finance stock data                  |
| Technical Indicators | Real and short-history data                    |
| ML Model             | Training, chronological testing and prediction |
| Full Integration     | Real stock data with Gemini agents             |
| Dashboard            | Headless testing with stand-in data            |

**Testing note:** Headless dashboard tests do not establish successful browser rendering or live dashboard integration. Complete those tests against the actual application before claiming full end-to-end verification.

---

## ⚠️ Limitations

This project has several important limitations:

- Stock market movements are difficult to predict, particularly over short periods.
- ML classification performance may be close to or below the baseline.
- Random Forest tree-vote percentages are not calibrated probabilities.
- The model uses a limited set of technical indicators.
- Price-based features such as SMA, EMA and MACD are not normalized relative to the closing price.
- Historical test observations have overlapping five-day target windows, so evaluation observations are not fully independent.
- AI agents can misunderstand evidence, make unsupported assumptions or overlook important information.
- The Judge may not always identify incorrect arguments.
- Fundamental analysis and news sentiment are not fully incorporated into the current debate evidence.
- Yahoo Finance data is unofficial and may be delayed, incomplete or adjusted.
- Available company symbols may change over time.

The application should therefore be treated as an educational analytical tool rather than a financial decision-making system.

---

## 🔮 Future Improvements

Potential improvements include:

- Stock-to-stock comparison.
- Improved ML features using normalized technical indicators.
- Walk-forward model validation.
- More robust prediction evaluation.
- Fundamental analysis using financial statements.
- News sentiment analysis with sourced articles.
- Stock watchlists and historical analysis tracking.
- Better model explainability using feature importance.
- Automated unit and integration testing.

---

## 🎯 Project Objective

The main objective of Bull & Bear is to explore how multi-agent artificial intelligence and traditional machine learning can work together in financial data analysis.

Rather than relying on a single AI-generated opinion, the application presents opposing arguments, evaluates their supporting evidence and provides an independent machine learning classification.

It demonstrates the practical integration of:

- Multi-Agent AI Systems
- Generative AI
- Machine Learning
- Financial Data Analysis
- Technical Indicators
- Interactive Data Visualization

---

## 👨‍💻 Author

**Mukund Sharma**

B.Tech – Computer Science and Engineering (AI/ML)

GitHub: [mukund-codes](https://github.com/mukund-codes)

LinkedIn: [Mukund Sharma](https://www.linkedin.com/in/mukund-sharma31)

---

*Built as an educational project exploring the intersection of Artificial Intelligence, Machine Learning and Financial Analytics.*
