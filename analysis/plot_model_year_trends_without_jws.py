"""Generate annual trend charts without JWS."""

from plot_model_year_trends import generate_figures


if __name__ == "__main__":
    generate_figures(include_jws=False)
