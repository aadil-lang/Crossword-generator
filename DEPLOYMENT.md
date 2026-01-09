# Deployment Guide

This application requires system dependencies (LaTeX, ImageMagick, poppler) and cannot run on serverless platforms like Vercel. Use one of these platforms instead:

## 🚂 Railway (Recommended - Easiest)

### Steps:
1. **Sign up** at [railway.app](https://railway.app)
2. **Connect GitHub** repository
3. **Create New Project** → Deploy from GitHub repo
4. **Set Environment Variables** in Railway dashboard:
   - `OPENAI_API_KEY` - Your OpenAI API key
   - `GOOGLE_API_KEY` - Your Google Gemini API key
   - `PORT` - Will be set automatically (optional)
5. **Deploy** - Railway will automatically detect the Dockerfile and deploy

### CLI Method (Alternative):
```bash
npm i -g @railway/cli
railway login
railway init
railway up
```

Railway will automatically:
- Build the Docker image
- Install all system dependencies
- Deploy your application
- Provide a public URL

---

## 🎨 Render

### Steps:
1. **Sign up** at [render.com](https://render.com)
2. **New** → Web Service
3. **Connect** your GitHub repository
4. **Configure**:
   - Name: `tikz-image-generator`
   - Environment: `Docker`
   - Dockerfile Path: `./Dockerfile`
   - Docker Context: `.`
5. **Set Environment Variables**:
   - `OPENAI_API_KEY`
   - `GOOGLE_API_KEY`
   - `PORT=5000`
6. **Deploy**

Render will use the `render.yaml` configuration automatically.

---

## 🪰 Fly.io

### Steps:
1. **Install Fly CLI**:
   ```bash
   curl -L https://fly.io/install.sh | sh
   ```

2. **Login**:
   ```bash
   fly auth login
   ```

3. **Launch** (first time):
   ```bash
   fly launch
   ```
   - Choose app name (or use default)
   - Select region
   - Don't deploy yet (we'll set secrets first)

4. **Set Secrets**:
   ```bash
   fly secrets set OPENAI_API_KEY=your_key_here
   fly secrets set GOOGLE_API_KEY=your_key_here
   ```

5. **Deploy**:
   ```bash
   fly deploy
   ```

6. **Open**:
   ```bash
   fly open
   ```

---

## 🔧 Environment Variables

All platforms require these environment variables:

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key | Yes (if using OpenAI) |
| `GOOGLE_API_KEY` | Google Gemini API key | Yes (if using Gemini) |
| `PORT` | Server port | Auto-set by platform |
| `FLASK_DEBUG` | Enable debug mode | No (default: False) |

---

## 📋 System Dependencies

The Dockerfile automatically installs:
- **LaTeX** (texlive-latex-base, texlive-latex-extra)
- **ImageMagick** (for PDF to PNG conversion)
- **Poppler** (pdftoppm for PDF to PNG conversion)

These are required for the application to function.

---

## 🐛 Troubleshooting

### Build Fails
- Check that Dockerfile is in the root directory
- Verify all files are committed to Git
- Check platform logs for specific errors

### Application Crashes
- Verify environment variables are set correctly
- Check application logs in platform dashboard
- Ensure API keys are valid

### Images Not Generating
- Check that system dependencies are installed (they should be via Dockerfile)
- Verify API keys have sufficient credits/quota
- Check application logs for specific errors

---

## 💰 Pricing

### Railway
- **Free Tier**: $5 credit/month
- **Hobby**: $20/month (includes $5 credit)
- Good for: Development and small projects

### Render
- **Free Tier**: Available (with limitations)
- **Starter**: $7/month per service
- Good for: Small to medium projects

### Fly.io
- **Free Tier**: 3 shared VMs
- **Paid**: Pay-as-you-go
- Good for: Flexible scaling

---

## 🎯 Recommendation

**Start with Railway** - it's the easiest to set up and has a generous free tier for testing.

