# Dataset

Download one of these from Kaggle (free account) and place the files here:

1. **Fake and Real News Dataset** (Clément Bisaillon) -> `Fake.csv` and `True.csv`
2. **WELFake** -> `WELFake_Dataset.csv`

CSV files are git-ignored (they are large). Then run, from the `ml_model` folder:

    python train.py --dataset kaggle --data-path dataset
