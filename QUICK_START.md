# Quick Start Guide

## 1. Install Dependencies

```bash
pip install -r requirements.txt
```

## 2. Test Setup

```bash
python test_setup.py
```

## 3. Create Test Images (Optional)

```bash
python create_test_image.py
```

## 4. Test in Dry Run Mode

Test a single product without actually publishing:

```bash
python src/main.py --folder products/example-product --dry-run
```

## 5. Publish a Product

When ready with real product images:

```bash
python src/main.py --folder products/example-product
```

## 6. Batch Processing

Process all products at once:

```bash
python src/main.py --batch
```

## Creating Your Own Product

1. Create a new folder:
```bash
mkdir products/my-product
```

2. Copy and edit the YAML template:
```bash
cp products/example-product/product.yml products/my-product/
# Edit products/my-product/product.yml with your details
```

3. Add your product images (JPG or PNG):
- Minimum 1 image
- Recommended 3-6 images
- Size: 40x40 to 1920x1920 pixels

4. Publish:
```bash
python src/main.py --folder products/my-product
```

## Common Commands

```bash
# List available products
python src/main.py

# Test without publishing
python src/main.py --folder products/my-product --dry-run

# Skip duplicate check
python src/main.py --folder products/my-product --no-duplicate-check

# Verbose logging
python src/main.py --folder products/my-product --verbose

# Process all products
python src/main.py --batch
```

## Troubleshooting

### Token Expired
- The script will try to refresh automatically
- If it fails, get new tokens and update `.env`

### API Errors
- Check your token has necessary scopes
- Ensure you're using the correct site_id (MLB for Brazil)
- Verify your account has selling permissions

### Image Issues
- Ensure images are JPG or PNG
- Check size is between 40x40 and 1920x1920 pixels
- File size should be under 10MB

## Support

Check the logs in `logs/` directory for detailed error information.