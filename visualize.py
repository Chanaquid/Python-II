import matplotlib.pyplot as plt
import pandas as pd

def plot_scatter(df: pd.DataFrame) -> None:
    plt.figure()
    plt.scatter(df["sepal_length"], df["petal_length"])
    plt.xlabel("Sepal Length (cm)")
    plt.ylabel("Petal Length (cm)")
    plt.title("Scatter Plot: Sepal Length vs Petal Length (Iris-setosa)")
    plt.savefig("Output/scatter.png")


def plot_histogram(df: pd.DataFrame) -> None:
    plt.figure()
    plt.hist(df["petal_width"], bins=10)
    plt.xlabel("Petal Width (cm)")
    plt.ylabel("Frequency")
    plt.title("Histogram: Petal Width (Iris-setosa)")
    plt.savefig("Output/histogram.png")


def plot_boxplots(df: pd.DataFrame) -> None:
    cols = ["sepal_length", "sepal_width", "petal_length", "petal_width"]

    fig, axes = plt.subplots(2, 2, figsize=(10, 6))
    fig.suptitle("Boxplots of Iris-setosa Measurements")

    axes = axes.flatten()
    for ax, c in zip(axes, cols):
        ax.boxplot(df[c].dropna())
        ax.set_title(c)
        ax.set_ylabel("cm")

    plt.tight_layout()
    plt.savefig("Output/boxplots.png")
