module.exports = {
  apps: [
    {
      name: "TerasBot-core",
      script: "bot_uusi.py",
      interpreter: "python3",
      env: {
        DISCORD_TOKEN: process.env.DISCORD_TOKEN || "",
        MONGODB_URL: process.env.MONGODB_URL || process.env.MONGO_URL || "",
        GROQ_API_KEY: process.env.GROQ_API_KEY || ""
      }
    }
  ]
};