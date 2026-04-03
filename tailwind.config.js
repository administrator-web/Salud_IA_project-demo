/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./saludapp/**/*.py",
    "./static/**/*.js",

  ],
  theme: {
    extend: {
      colors: {
        black: "#000000",       // Negro
        white: "#FFFFFF",       // Blanco```
        primary: "#00A884",     // Verde médico
        secondary: "#0099CC",   // Azul acento
        light: "#F5F6F7",       // Fondo claro
        dark: "#333333",        // Texto oscuro
        success: "#4CAF50",     // Verde éxito
        danger: "#E53935",      // Rojo alerta
      },
    },
  },
  plugins: [],
}