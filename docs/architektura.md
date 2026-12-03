# Dokument architektury rozwiązania – StoreFlow

## 1. Diagramy architektury C4 (Zadanie S1-07)

### 1.1. Diagram kontekstu (C4 – Level 1)
Przedstawia system StoreFlow oraz jego użytkowników (Administratora i Pracownika) w środowisku małego sklepu detalicznego.

```mermaid
C4Context
    title Diagram kontekstu systemu StoreFlow (C1)

    Person(admin, "Administrator / Kierownik", "Zarządza asortymentem, kategoriami, dostawcami oraz kontami użytkowników.")
    Person(worker, "Pracownik / Magazynier", "Przegląda stany magazynowe, rejestruje przyjęcia (PZ) i wydania (WZ) towaru.")

    System(storeflow, "StoreFlow", "Aplikacja internetowa do ewidencji produktów i kontroli stanów magazynowych.")

    Rel(admin, storeflow, "Zarządza katalogiem i konfiguracją", "HTTPS / Przeglądarka")
    Rel(worker, storeflow, "Rejestruje ruchy magazynowe i sprawdza stany", "HTTPS / Przeglądarka")
```

### 1.2. Diagram kontenerów (C4 – Level 2)
Przedstawia podział wykonawczy systemu na warstwę kliencką w przeglądarce, serwerowe REST API we Flasku oraz bazę danych SQLite.

```mermaid
flowchart TB
    user["Użytkownik (Admin / Pracownik)<br/><i>Korzysta z systemu przez przeglądarkę</i>"]

    subgraph storeflow ["System StoreFlow"]
        web["<b>Interfejs webowy</b><br/>[HTML5, CSS3, Bootstrap 5, JS]<br/>Prezentuje widoki, obsługuje formularze i komunikuje się z API przez Fetch/JSON"]
        backend["<b>Aplikacja backendowa (REST API)</b><br/>[Python 3.12, Flask, Flask-Login]<br/>Udostępnia endpointy /api/*, zarządza sesją, rolami oraz logiką PZ/WZ"]
        db[("<b>Baza danych</b><br/>[SQLite 3 + SQLAlchemy]<br/>Przechowuje użytkowników, produkty, kategorie, dostawców i ruchy")]
    end

    user -- "Obsługuje interfejs (HTTP/HTTPS)" --> web
    web -- "Wysyła żądania JSON (GET/POST/PUT/DELETE)" --> backend
    backend -- "Odczytuje i zapisuje dane (SQL)" --> db
```

---

## 2. Styl architektoniczny i stos technologiczny

### 2.1. Styl architektoniczny
System wykorzystuje **architekturę warstwową (Layered Architecture)** z wyraźnym rozdzieleniem odpowiedzialności w strukturze katalogów aplikacji:
1. **Warstwa prezentacji (`app/routes/` + klient HTML/JS):** kontrolery REST API odbierają żądania HTTP w formacie JSON, weryfikują stan sesji oraz uprawnienia (`admin`, `employee`), walidują dane wejściowe i zwracają ustandaryzowane odpowiedzi JSON wraz z odpowiednimi kodami statusu HTTP.
2. **Warstwa logiki biznesowej (`app/services/`):** realizuje reguły domenowe (np. przeliczanie stanów magazynowych przy przyjęciu i wydaniu, blokada wydania powyżej dostępnego stanu, weryfikacja uprawnień). Jest niezależna od warstwy HTTP, co umożliwia jej bezpośrednie testowanie jednostkowe.
3. **Warstwa dostępu do danych (`app/models/`):** definiuje encje i relacje bazodanowe za pomocą ORM SQLAlchemy (w tym metody hashowania i weryfikacji haseł w modelu `User`) oraz odpowiada za trwałość zapisu w bazie SQLite.

### 2.2. Stos technologiczny z uzasadnieniem
- **Python 3.12 + Flask + Flask-Login:** lekki mikroframework zapewniający pełną kontrolę nad architekturą warstwową, prostą obsługę sesji opartej na plikach cookie oraz czytelny routing REST API.
- **HTML5 + Bootstrap 5 + Vanilla JS (Fetch API):** lekki interfejs przeglądarkowy komunikujący się asynchronicznie z endpointami `/api/*` w formacie JSON, bez konieczności budowania rozbudowanego procesu kompilacji SPA.
- **SQLite + SQLAlchemy:** plikowa relacyjna baza danych nie wymaga uruchamiania zewnętrznego serwera DB (ułatwia uruchomienie jednym poleceniem na czystym środowisku), a SQLAlchemy zapewnia bezpieczne zapytania i czytelne relacje.
- **pytest + pytest-cov + ruff:** narzędzia zapewniające automatyczne testy jednostkowe i integracyjne (min. 60% pokrycia logiki) oraz jednolity styl kodu.

---

## 3. Model danych (ERD)
*(Sekcja uzupełniana wspólnie z zadaniem S1-10 – diagram ERD obejmujący encje: `User`, `Product`, `Category`, `Supplier`, `InventoryMovement` oraz ich klucze główne i obce).*

---

## 4. Specyfikacja interfejsów i diagramy sekwencji (Zadanie S1-08)

### 4.1. Specyfikacja interfejsów warstwy prezentacji (Endpointy REST API)

| Metoda | Ścieżka | Rola | Dane wejściowe (JSON / Query) | Odpowiedź / Rezultat |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Publiczny | Brak | `200 OK` – `{"status": "ok", "service": "StoreFlow API"}` |
| `POST` | `/api/login` | Publiczny | `{"username": "...", "password": "..."}` | `200 OK` – utworzenie sesji i `{"message": "Login successful"}`; `400` przy błędnym formacie; `401` przy błędnych danych |
| `POST` | `/api/logout` | Zalogowany | Cookie sesyjne | `200 OK` – zakończenie sesji i `{"message": "Logout successful"}`; `401` bez aktywnej sesji |
| `GET` | `/api/profile` | Admin, Pracownik | Cookie sesyjne | `200 OK` – dane zalogowanego użytkownika (w tym `role`); `401`/`403` przy braku uprawnień |
| `GET` | `/api/admin/users` | Admin | Cookie sesyjne | `200 OK` – lista użytkowników (bez haseł); `401` bez sesji; `403` dla roli innej niż `admin` |
| `GET` | `/api/products` | Admin, Pracownik | Filtry opcjonalne (`q`, `category_id`) | `200 OK` – lista produktów z aktualnym stanem magazynowym |
| `POST` | `/api/products` | Admin | `name`, `sku`, `category_id`, `supplier_id`, `min_stock` | `201 Created` – zapis nowego produktu w bazie lub `400` z błędami walidacji |
| `PUT` | `/api/products/<id>` | Admin | Zaktualizowane pola produktu | `200 OK` – aktualizacja rekordu produktu lub `400`/`404` |
| `DELETE` | `/api/products/<id>` | Admin | `id` produktu w ścieżce | `200 OK` / `204 No Content` – usunięcie lub dezaktywacja produktu |
| `POST` | `/api/movements/in` | Admin, Pracownik | `{"product_id": int, "quantity": int (> 0), "note": str}` | `201 Created` – rejestracja przyjęcia (PZ) i zwiększenie `stock_quantity` |
| `POST` | `/api/movements/out` | Admin, Pracownik | `{"product_id": int, "quantity": int (> 0), "note": str}` | `201 Created` – rejestracja wydania (WZ) i zmniejszenie stanu (lub `400`/`409` przy braku towaru) |

### 4.2. Diagramy sekwencji UML

#### Przypadek użycia 1: Logowanie użytkownika (`US-01`)

```mermaid
sequenceDiagram
    actor U as Użytkownik / Klient
    participant R as AuthRoute (/api/login)
    participant M as UserModel (SQLite)
    participant FL as Flask-Login (Sesja)

    U->>R: POST /api/login {"username", "password"}
    R->>R: Walidacja JSON i typów pól (400 jeśli błędne)
    R->>M: Zapytanie o użytkownika po username
    M-->>R: Obiekt User (lub None)
    R->>M: user.check_password(password)
    alt Poprawne dane
        R->>FL: login_user(user) – zapis sesji w cookie
        R-->>U: 200 OK {"message": "Login successful"}
    else Błędne dane lub brak użytkownika
        R-->>U: 401 Unauthorized {"error": "..."}
    end
```

#### Przypadek użycia 2: Wydanie towaru z magazynu – WZ (`US-09`)

```mermaid
sequenceDiagram
    actor P as Pracownik / Admin
    participant R as MovementRoute (/api/movements/out)
    participant S as InventoryService
    participant PM as ProductModel
    participant MM as MovementModel

    P->>R: POST /api/movements/out {"product_id", "quantity"}
    R->>R: Weryfikacja sesji (401/403) oraz walidacja JSON i quantity > 0 (400)
    R->>S: register_issue(product_id, quantity, user_id)
    S->>PM: get_by_id(product_id)
    PM-->>S: Product (current_stock)
    alt current_stock >= quantity
        S->>PM: update_stock(current_stock - quantity)
        S->>MM: create_movement(type="OUT", quantity, user_id)
        S-->>R: Zwraca utworzony ruch magazynowy
        R-->>P: 201 Created (JSON ze szczegółami operacji WZ)
    else current_stock < quantity
        S-->>R: Rzuca InsufficientStockError
        R-->>P: 400 / 409 JSON {"error": "Niewystarczający stan magazynowy"}
    end
```

---

## 5. Zapisy decyzji architektonicznych – ADR (Zadanie S1-09)

### ADR-01: Wybór bazy danych SQLite z ORM SQLAlchemy
- **Kontekst:** Aplikacja wymaga trwałego przechowywania danych dla minimum 3 powiązanych encji oraz uruchomienia projektu na czystym środowisku przez prowadzącego bez skomplikowanej konfiguracji.
- **Decyzja:** Zastosowanie relacyjnej bazy danych SQLite zarządzanej przez bibliotekę SQLAlchemy.
- **Rozważane alternatywy:** PostgreSQL oraz MySQL uruchamiane jako osobne usługi lub kontenery.
- **Konsekwencje:**
  - *Pozytywne:* Brak konieczności instalowania i konfigurowania zewnętrznego serwera bazy danych, błyskawiczne testy integracyjne w pamięci (`sqlite:///:memory:`), łatwe przenoszenie środowiska.
  - *Negatywne:* Ograniczona współbieżność zapisu przy dużym ruchu (akceptowalne w skali małego sklepu detalicznego).

### ADR-02: Zastosowanie architektury warstwowej w aplikacji Flask
- **Kontekst:** Wymagania projektowe nakazują oddzielenie logiki biznesowej od warstwy prezentacji i dostępu do danych oraz osiągnięcie minimum 60% pokrycia testami jednostkowymi logiki biznesowej.
- **Decyzja:** Podział kodu na trzy niezależne warstwy: `routes` (endpointy REST API), `services` (logika biznesowa) oraz `models` (encje bazodanowe).
- **Rozważane alternatywy:** Umieszczanie zapytań do bazy i walidacji bezpośrednio w funkcjach widoku Flaska.
- **Konsekwencje:**
  - *Pozytywne:* Możliwość pisania szybkich i izolowanych testów jednostkowych dla reguł magazynowych (np. blokady ujemnych stanów), łatwiejszy podział pracy w 4-osobowym zespole.
  - *Negatywne:* Większa liczba plików i konieczność przekazywania danych między warstwami.

### ADR-03: Komunikacja klient–serwer przez JSON REST API z sesją cookie
- **Kontekst:** Zespół musi dostarczyć działające MVP z walidacją danych wejściowych i automatycznymi testami API (`pytest`) w czasie 3 sprintów, pracując w stosie Python + Flask.
- **Decyzja:** Udostępnienie całej logiki backendowej pod prefiksem `/api/*` w standardzie JSON REST API z uwierzytelnianiem opartym na sesji (`Flask-Login`) oraz lekkim interfejsem webowym (HTML5 + Bootstrap 5 + Fetch API) po stronie klienta.
- **Rozważane alternatywy:** Klasyczne renderowanie widoków po stronie serwera (SSR z formularzami HTML i przekierowaniami `302`) oraz osobny projekt SPA w React/Vue z tokenami JWT.
- **Konsekwencje:**
  - *Pozytywne:* Jedno spójne repozytorium i pojedynczy proces uruchomieniowy (`python run.py`), łatwe i precyzyjne testowanie automatyczne wszystkich endpointów i kodów HTTP (`200`, `400`, `401`, `403`), brak konieczności ręcznej obsługi odświeżania tokenów JWT.
  - *Negatywne:* Konieczność obsługi zapytań asynchronicznych i aktualizacji DOM po stronie JavaScriptu w interfejsie użytkownika.

---

## 6. Realizacja wymagań niefunkcjonalnych
- **Bezpieczeństwo haseł i sekretów:** Hasła użytkowników są hashowane przed zapisem do bazy za pomocą funkcji `generate_password_hash` z biblioteki `werkzeug.security`. Klucze konfiguracyjne (`SECRET_KEY`, ścieżka bazy, `SESSION_COOKIE_SECURE`) są wczytywane ze zmiennych środowiskowych (`.env`), a plik `.env` jest wykluczony z repozytorium przez `.gitignore`.
- **Kontrola dostępu (Autoryzacja):** Dostęp do chronionych endpointów oraz zasobów administracyjnych (zarządzanie użytkownikami, dodawanie, edycja i usuwanie produktów) jest chroniony dekoratorami oraz serwisem uprawnień sprawdzającym zalogowanie (`401`) oraz wymaganą rolę (`admin` / `employee`, zwracając `403` przy braku uprawnień).
- **Walidacja danych i użyteczność:** Warstwa API weryfikuje poprawność formatu JSON, typy danych, obecność wymaganych pól, unikalność kodu SKU oraz dodatnie ilości przy operacjach PZ/WZ, zwracając czytelne komunikaty błędów (`400 Bad Request`).
- **Wydajność i niezawodność:** Indeksowanie kluczowych kolumn (`sku`, `username`) oraz obsługa transakcji w SQLAlchemy zapewniają spójność stanów magazynowych nawet w przypadku przerwania operacji lub restartu aplikacji.
