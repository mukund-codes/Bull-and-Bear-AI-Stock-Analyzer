"""Debate Manager: coordinates the whole Bull & Bear analysis."""

import sys

import config
from agents.bear_agent import run_bear_agent
from agents.bull_agent import build_evidence, run_bull_agent
from agents.judge_agent import run_judge_agent
from analysis.indicators import calculate_indicators, get_latest_indicators
from analysis.ml_model import (
    BEARISH_THRESHOLD,
    BULLISH_THRESHOLD,
    HORIZON_DAYS,
    predict_market_condition,
    train_model,
)
from stock_data import StockDataError, get_stock_data


def _run_agent(agent_function, stock_info, indicators):
    """Run one agent and record either its reply or its error."""
    try:
        # Each agent gets its own copy, so neither can change the other's data.
        reply = agent_function(dict(stock_info), dict(indicators))
        return {"success": True, "response": reply, "error": None}
    except config.GeminiError as error:
        return {"success": False, "response": None, "error": str(error)}
    except Exception as error:  # unexpected problem: keep the other agent alive
        message = f"Unexpected error ({type(error).__name__}): {error}"
        return {"success": False, "response": None, "error": message}


def run_debate(stock_info, indicators):
    """Run both agents and return everything in one dictionary.

    Returns:
        complete: True only if both agents succeeded.
        evidence: the text both agents analysed.
        bull, bear: each has "success", "response" and "error".

    Raises ValueError if stock information or indicators are empty.
    """
    if not stock_info or not indicators:
        raise ValueError("Stock information and indicators are both required.")

    bull = _run_agent(run_bull_agent, stock_info, indicators)
    bear = _run_agent(run_bear_agent, stock_info, indicators)

    return {
        "complete": bull["success"] and bear["success"],
        "evidence": build_evidence(stock_info, indicators),
        "bull": bull,
        "bear": bear,
    }


def _format_ml_result(prediction):
    """Describe the ML result in text for the Judge, including its weaknesses."""
    metrics = prediction["metrics"]
    votes = ", ".join(
        f"{name} {value:.0%}" for name, value in prediction["probabilities"].items()
    )
    return (
        f"Random Forest classification on {prediction['date']}: "
        f"{prediction['condition']} (tree votes: {votes}).\n"
        f"It classifies the next {HORIZON_DAYS} trading days: BULLISH above "
        f"{BULLISH_THRESHOLD}%, BEARISH below {BEARISH_THRESHOLD}%, else NEUTRAL.\n"
        f"Test accuracy {metrics['accuracy']:.0%} against a baseline of "
        f"{metrics['baseline_accuracy']:.0%}; macro F1 {metrics['f1_score']:.2f}.\n"
        "The votes are not real-world probabilities."
    )


def analyze_stock(symbol, period="5y"):
    """Run the full analysis for one stock and return everything.

    This never raises for expected problems. Check "success", "errors" and
    "warnings". Anything that could not be produced stays None.
    """
    result = {
        "success": False,          # True once stock data and indicators exist
        "symbol": symbol,
        "period": period,
        "stock_info": None,
        "history": None,
        "indicators": None,
        "ml_prediction": None,
        "ml_metrics": None,
        "bull_response": None,
        "bear_response": None,
        "debate_status": "not_run",  # complete, incomplete, failed or not_run
        "judge_verdict": None,
        "judge_explanation": None,
        "judged_by_ai": False,
        "errors": [],
        "warnings": [],
    }

    # Steps 1-3: data and indicators. Without these we cannot continue.
    try:
        data = get_stock_data(symbol, period)
        history = data["history"]
        indicator_data = calculate_indicators(history)  # all days, for ML
        indicators = get_latest_indicators(history)     # newest day, for agents
    except (StockDataError, ValueError) as error:
        result["errors"].append(f"Stock data: {error}")
        return result

    latest_date = str(history.index[-1].date())
    stock_info = dict(data["info"])
    # The agents need the price to compare it with the moving averages.
    stock_info["latest_close_inr"] = round(float(history["Close"].iloc[-1]), 2)
    stock_info["latest_close_date"] = latest_date

    result.update(
        success=True,
        symbol=data["symbol"],
        stock_info=stock_info,
        history=history,
        indicators=indicators,
    )
    if data["info_warning"]:
        result["warnings"].append(f"Company information: {data['info_warning']}")

    missing = [name for name, value in indicators.items() if value is None]
    if missing:
        result["warnings"].append(f"Indicators not available: {', '.join(missing)}")

    # Steps 4-5: machine learning. A failure here does not stop the debate.
    ml_text = None
    try:
        model, metrics = train_model(indicator_data)
        result["ml_metrics"] = metrics
        prediction = predict_market_condition(indicator_data, model)
        result["ml_prediction"] = {
            key: prediction[key] for key in ("condition", "probabilities", "date")
        }
        ml_text = _format_ml_result(prediction)
    except Exception as error:  # any ML problem: report it, never guess a result
        result["warnings"].append(f"ML model: {error}")

    if len(missing) == len(indicators):
        result["errors"].append("Debate skipped: no indicators could be calculated.")
        return result

    # Step 6: Bull and Bear agents.
    debate = None
    try:
        debate = run_debate(stock_info, indicators)
        for side in ("bull", "bear"):
            result[f"{side}_response"] = debate[side]["response"]
            if not debate[side]["success"]:
                result["errors"].append(
                    f"{side.title()} Agent: {debate[side]['error']}"
                )
        succeeded = sum(debate[side]["success"] for side in ("bull", "bear"))
        result["debate_status"] = ["failed", "incomplete", "complete"][succeeded]
    except Exception as error:  # keep the data and ML results collected so far
        result["debate_status"] = "failed"
        result["errors"].append(f"Debate: {type(error).__name__}: {error}")

    # Step 7: the Judge runs only if BOTH agents succeeded.
    if result["debate_status"] != "complete":
        result["judge_verdict"] = "INSUFFICIENT EVIDENCE"
        result["warnings"].append(
            "Judge skipped: it needs successful replies from both the Bull "
            "and Bear agents."
        )
        return result

    try:
        judgement = run_judge_agent(
            debate["evidence"],
            result["bull_response"],
            result["bear_response"],
            ml_result=ml_text,
        )
        result["judge_verdict"] = judgement["verdict"]
        result["judge_explanation"] = judgement["report"]
        result["judged_by_ai"] = judgement["judged"]
    except Exception as error:  # verdict stays None; everything else is kept
        result["errors"].append(f"Judge Agent: {error}")

    return result


# This part runs only when you test this file directly.
if __name__ == "__main__":
    symbol = sys.argv[1] if len(sys.argv) > 1 else "RELIANCE.NS"
    period = sys.argv[2] if len(sys.argv) > 2 else "5y"

    print(f"Analysing {symbol} ({period}). This can take a few minutes...")
    result = analyze_stock(symbol, period)

    for key in ("symbol", "success", "stock_info", "indicators", "ml_prediction"):
        print(f"\n{key}: {result[key]}")

    metrics = result["ml_metrics"]
    if metrics:
        print("\nML EVALUATION")
        for key, value in metrics.items():
            if key == "confusion_matrix":
                print(value.to_string())
            else:
                print(f"  {key}: {value}")

    for key in ("bull_response", "bear_response", "judge_explanation"):
        print(f"\n===== {key.upper()} =====")
        print(result[key] or "Not available")

    print("\nDebate status:", result["debate_status"])
    print("Judge verdict:", result["judge_verdict"] or "No verdict")
    print("Judged by AI:", result["judged_by_ai"])
    print("Warnings:", result["warnings"] or "None")
    print("Errors:", result["errors"] or "None")