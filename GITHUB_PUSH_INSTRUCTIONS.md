# How to Push Code to GitHub

Follow these steps to push your code to GitHub:

## Step 1: Stage All Changes

```bash
cd /Users/rasimaliyev/Downloads/lead_testing
git add .
```

This will stage all modified and new files.

## Step 2: Commit Your Changes

```bash
git commit -m "Add Railway deployment support with Flask web app"
```

## Step 3: Create a GitHub Repository

1. Go to [github.com](https://github.com) and sign in
2. Click the **"+"** icon in the top right → **"New repository"**
3. Name your repository (e.g., `lead-testing` or `industry-classification-processor`)
4. Choose **Public** or **Private**
5. **DO NOT** initialize with README, .gitignore, or license (you already have these)
6. Click **"Create repository"**

## Step 4: Add GitHub Remote

After creating the repository, GitHub will show you commands. Use this one:

```bash
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
```

Replace:
- `YOUR_USERNAME` with your GitHub username
- `YOUR_REPO_NAME` with the repository name you created

**Example:**
```bash
git remote add origin https://github.com/johndoe/lead-testing.git
```

## Step 5: Push to GitHub

```bash
git branch -M main
git push -u origin main
```

If prompted for credentials:
- **Username:** Your GitHub username
- **Password:** Use a **Personal Access Token** (not your GitHub password)
  - Create one at: https://github.com/settings/tokens
  - Select "repo" scope
  - Copy the token and use it as your password

## Alternative: Using SSH (Recommended)

If you prefer SSH (no password needed):

1. **Add SSH remote instead:**
   ```bash
   git remote add origin git@github.com:YOUR_USERNAME/YOUR_REPO_NAME.git
   ```

2. **Push:**
   ```bash
   git push -u origin main
   ```

## Quick Command Summary

```bash
# Navigate to project
cd /Users/rasimaliyev/Downloads/lead_testing

# Stage all changes
git add .

# Commit
git commit -m "Add Railway deployment support with Flask web app"

# Add remote (replace with your repo URL)
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git

# Push to GitHub
git push -u origin main
```

## Troubleshooting

### If you get "remote origin already exists"
```bash
git remote remove origin
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
```

### If you need to update an existing remote
```bash
git remote set-url origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
```

### If push is rejected
```bash
git pull origin main --allow-unrelated-histories
git push -u origin main
```

## After Pushing

Once your code is on GitHub, you can:
1. Go to Railway.app
2. Create a new project
3. Select "Deploy from GitHub repo"
4. Choose your repository
5. Railway will automatically deploy!
