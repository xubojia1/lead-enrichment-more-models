# Model Comparison & Pricing Guide

## Overview

This application now supports multiple AI models with transparent pricing information, allowing you to compare and choose the most cost-effective model for your CSV processing needs.

## Available Models

The application includes 12 different models from various providers, sorted by cost-effectiveness:

### Ultra-Cheap Options (Best for High Volume)
1. **Meta Llama 3.1 8B** - $0.05/$0.15 per 1M tokens
2. **Google Gemini 2.0 Flash** - $0.075/$0.30 per 1M tokens
3. **DeepSeek Chat** - $0.14/$0.28 per 1M tokens

### Cost-Effective Options (Best Balance)
4. **OpenAI GPT-4o Mini** (Current Default) - $0.15/$0.60 per 1M tokens
5. **Anthropic Claude 3 Haiku** - $0.25/$1.25 per 1M tokens
6. **Qwen 2.5 72B** - $0.55/$0.55 per 1M tokens

### Premium Options (Highest Quality)
7. **Meta Llama 3.1 70B** - $0.59/$0.79 per 1M tokens
8. **Groq Llama 3.1 70B** - $0.59/$0.79 per 1M tokens (Ultra-fast)
9. **OpenAI GPT-4o** - $2.50/$10.00 per 1M tokens
10. **Anthropic Claude 3 Sonnet** - $3.00/$15.00 per 1M tokens

## How to Use Model Comparison

1. **View Model Comparison Table**
   - In the Configuration section, click on "💰 Model Comparison & Pricing"
   - This expands a detailed comparison table showing:
     - Model name and provider
     - Input/Output pricing per 1M tokens
     - Estimated cost per 1,000 rows
     - Speed rating (⚡⚡⚡ = very fast)
     - Quality rating (⭐⭐⭐⭐⭐ = very high)
     - Best use case description

2. **Select a Model**
   - Click on any row in the comparison table to select that model
   - Or use the dropdown menu to select a model
   - The selected model will be highlighted in the table

3. **Understand Pricing**
   - Pricing is shown per 1 million tokens
   - Estimated cost per 1K rows assumes ~500 input tokens + ~50 output tokens per row
   - Actual costs may vary based on your data

## Model Selection Recommendations

### For High-Volume Processing (10,000+ rows)
- **Best Choice**: Meta Llama 3.1 8B or Google Gemini 2.0 Flash
- **Why**: Lowest cost, good enough quality for bulk processing
- **Trade-off**: Slightly lower quality than premium models

### For Balanced Processing (1,000-10,000 rows)
- **Best Choice**: OpenAI GPT-4o Mini (current default) or Claude 3 Haiku
- **Why**: Excellent balance of cost and quality
- **Trade-off**: Moderate cost, reliable quality

### For Premium Quality (Small batches, critical accuracy)
- **Best Choice**: OpenAI GPT-4o or Claude 3 Sonnet
- **Why**: Highest accuracy and reasoning capabilities
- **Trade-off**: Higher cost, but best results

### For Speed-Critical Applications
- **Best Choice**: Groq Llama 3.1 70B
- **Why**: Extremely fast inference (800+ tokens/sec)
- **Trade-off**: Requires Groq API access

## Cost Estimation

The application automatically calculates costs based on:
- **Input tokens**: ~500 per row (company description + prompt)
- **Output tokens**: ~50 per row (industry classifications)

**Example Calculations:**
- GPT-4o Mini: ~$0.0003 per row = ~$0.30 per 1,000 rows
- Llama 3.1 8B: ~$0.0001 per row = ~$0.10 per 1,000 rows
- GPT-4o: ~$0.0018 per row = ~$1.80 per 1,000 rows

## Rate Limits & Capacity

All models support high-frequency requests suitable for CSV processing:
- **OpenRouter API**: Handles parallel requests efficiently
- **Recommended**: 5-10 parallel workers for optimal speed
- **Rate Limits**: Vary by model, but generally support 100+ requests/minute

## Updating Model Pricing

Model pricing is stored in `models_config.json`. To add or update models:

1. Edit `models_config.json`
2. Add model entry with:
   - `id`: OpenRouter model ID
   - `name`: Display name
   - `provider`: Provider name
   - `pricing`: `input_per_1m` and `output_per_1m` in USD
   - `context_window`: Token limit
   - `speed`: "very_fast", "fast", "medium", or "slow"
   - `quality`: "very_high", "high", "medium", or "low"
   - `best_for`: Description
   - `rate_limit`: Capacity description
   - `notes`: Additional information

3. Restart the application to load new models

## Notes

- **OpenRouter API**: All models are accessed through OpenRouter, which provides unified API access
- **Dynamic Pricing**: Cost calculations automatically use the correct pricing for each model
- **API Costs**: OpenRouter may add a small markup, but pricing shown is from the model providers
- **Testing**: Use "Test Mode" to try different models on a small sample before processing large files

## Support

For questions about model selection or pricing:
1. Check the comparison table in the UI
2. Review model notes in `models_config.json`
3. Test with a small sample using Test Mode
4. Monitor costs in real-time during processing
