"""Reproducible customer segmentation and inactivity analysis."""

from .pipeline import (
    build_customer_rfm,
    clean_transactions,
    run_pipeline,
    score_quantiles,
)

__all__ = ["build_customer_rfm", "clean_transactions", "run_pipeline", "score_quantiles"]
