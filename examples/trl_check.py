"""Call before constructing a TRL trainer; prefdiff itself loads no model."""

from prefdiff import warn_if_superseded
import warnings


def checked_trainer(model, tokenizer, train_dataset, config):
    from trl import DPOTrainer

    # Check raw rows before tokenization changes their representation.
    try:
        result = warn_if_superseded(train_dataset)
    except (ValueError, OSError) as error:
        warnings.warn(f"Dataset version check unavailable: {type(error).__name__}", stacklevel=2)
    else:
        print(result.summary())
    return DPOTrainer(model=model, processing_class=tokenizer, args=config,
                      train_dataset=train_dataset)
