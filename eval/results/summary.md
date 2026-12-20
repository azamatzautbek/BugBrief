| analyzer | valid | missing P | missing R | missing F1 | exact set | severity acc | severity ±1 |
|---|---|---|---|---|---|---|---|
| baseline | 1.0 | 0.675 | 0.963 | 0.794 | 0.278 | 0.611 | 0.833 |
| openrouter | 0.722 | 0.815 | 0.815 | 0.815 | 0.278 | 0.667 | 0.722 |

Same 13 cases where the LLM returned a valid report:

| analyzer | cases | missing P | missing R | missing F1 | exact set | severity acc |
|---|---|---|---|---|---|---|
| baseline | 13 | 0.759 | 0.978 | 0.854 | 0.385 | 0.615 |
| openrouter | 13 | 0.815 | 0.978 | 0.889 | 0.385 | 0.923 |
