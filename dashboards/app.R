# Radar de l'alternance — Dashboard R Shiny
# --------------------------------------------------------------
# Lit les vues d'analyse (sql/views.sql) dans PostgreSQL et restitue :
#   - une carte des offres actives (leaflet)
#   - le top des métiers ROME (barres)
#   - le flux hebdomadaire de nouvelles offres (ligne)
#   - un tableau détaillé
#
# Lancement :  R -e "shiny::runApp('dashboards', port = 8080)"
# Pré-requis : install.packages(c("shiny","DBI","RPostgres","leaflet",
#                                 "ggplot2","dplyr","DT"))
# Les identifiants DB sont lus depuis les variables d'environnement (.Renviron
# ou .env chargé au préalable) : PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD.

library(shiny)
library(DBI)
library(RPostgres)
library(leaflet)
library(ggplot2)
library(dplyr)
library(DT)

# --- Connexion (rouverte à chaque requête pour rester simple) ---
get_con <- function() {
  dbConnect(
    RPostgres::Postgres(),
    host     = Sys.getenv("PGHOST", "localhost"),
    port     = as.integer(Sys.getenv("PGPORT", "5432")),
    dbname   = Sys.getenv("PGDATABASE", "radar_alternance"),
    user     = Sys.getenv("PGUSER", "postgres"),
    password = Sys.getenv("PGPASSWORD", "")
  )
}

lire_vue <- function(nom_vue) {
  con <- get_con()
  on.exit(dbDisconnect(con))
  dbGetQuery(con, paste0("SELECT * FROM ", nom_vue))
}

# --- UI ---
ui <- fluidPage(
  titlePanel("Radar de l'alternance"),
  tags$p("Suivi des offres d'alternance — sources : France Travail & API Alternance."),
  tabsetPanel(
    tabPanel("Carte", leafletOutput("carte", height = 600)),
    tabPanel("Métiers", plotOutput("plot_rome", height = 500)),
    tabPanel("Flux hebdo", plotOutput("plot_flux", height = 400)),
    tabPanel("Détail", DTOutput("table"))
  )
)

# --- Server ---
server <- function(input, output, session) {

  carte_df <- reactive({ lire_vue("v_carte_offres") })
  rome_df  <- reactive({ lire_vue("v_offres_par_rome") })
  flux_df  <- reactive({ lire_vue("v_flux_hebdo") })

  output$carte <- renderLeaflet({
    df <- carte_df()
    leaflet(df) |>
      addTiles() |>
      addCircleMarkers(
        lng = ~longitude, lat = ~latitude,
        radius = 4, stroke = FALSE, fillOpacity = 0.6,
        popup = ~paste0("<b>", intitule, "</b><br>", commune, " (", code_rome, ")")
      )
  })

  output$plot_rome <- renderPlot({
    df <- rome_df() |> arrange(desc(nb_offres)) |> head(15)
    ggplot(df, aes(x = reorder(libelle, nb_offres), y = nb_offres)) +
      geom_col(fill = "#1f4e79") +
      coord_flip() +
      labs(x = NULL, y = "Nombre d'offres actives",
           title = "Top métiers recrutant en alternance") +
      theme_minimal(base_size = 13)
  })

  output$plot_flux <- renderPlot({
    df <- flux_df()
    ggplot(df, aes(x = semaine, y = nouvelles_offres)) +
      geom_line(color = "#1f4e79", linewidth = 1) +
      geom_point(color = "#1f4e79") +
      labs(x = NULL, y = "Nouvelles offres",
           title = "Flux hebdomadaire de nouvelles offres") +
      theme_minimal(base_size = 13)
  })

  output$table <- renderDT({
    datatable(carte_df(), options = list(pageLength = 25), rownames = FALSE)
  })
}

shinyApp(ui, server)
