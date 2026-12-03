\# Dokument architektury rozwiązania – StoreFlow



\## 1. Diagramy architektury C4 (Zadanie S1-07)



\### 1.1. Diagram kontekstu (C4 – Level 1)

Przedstawia system StoreFlow oraz jego użytkowników (Administratora i Pracownika) w środowisku małego sklepu detalicznego.



```mermaid

C4Context

&#x20;   title Diagram kontekstu systemu StoreFlow (C1)



&#x20;   Person(admin, "Administrator / Kierownik", "Zarządza asortymentem, kategoriami, dostawcami oraz kontami użytkowników.")

&#x20;   Person(worker, "Pracownik / Magazynier", "Przegląda stany magazynowe, rejestruje przyjęcia (PZ) i wydania (WZ) towaru.")



&#x20;   System(storeflow, "StoreFlow", "Aplikacja internetowa do ewidencji produktów i kontroli stanów magazynowych.")



&#x20;   Rel(admin, storeflow, "Zarządza katalogiem i konfiguracją", "HTTPS / Przeglądarka")

&#x20;   Rel(worker, storeflow, "Rejestruje ruchy magazynowe i sprawdza stany", "HTTPS / Przeglądarka")

```



\### 1.2. Diagram kontenerów (C4 – Level 2)

Przedstawia podział wykonawczy systemu na aplikację kliencką w przeglądarce, serwerową aplikację Flask oraz bazę danych SQLite.



```mermaid

C4Container

&#x20;   title Diagram kontenerów systemu StoreFlow (C2)



&#x20;   Person(user, "Użytkownik (Admin / Pracownik)", "Korzysta z systemu przez przeglądarkę internetową.")



&#x20;   Container\_Boundary(c1, "StoreFlow") {

&#x20;       Container(web\_ui, "Interfejs webowy", "HTML5, CSS3, Bootstrap 5, JavaScript", "Renderuje widoki, formularze i walidację po stronie klienta.")

&#x20;       Container(backend, "Aplikacja backendowa", "Python 3.12, Flask", "Obsługuje routing HTTP, sesje, autoryzację ról oraz logikę biznesową (PZ/WZ).")

&#x20;       ContainerDb(db, "Baza danych", "SQLite 3 (SQLAlchemy ORM)", "Przechowuje trwale użytkowników, produkty, kategorie, dostawców oraz historię operacji.")

&#x20;   }



&#x20;   Rel(user, web\_ui, "Obsługuje interfejs", "HTTP/HTTPS")

&#x20;   Rel(web\_ui, backend, "Wysyła formularze i żądania", "HTTP (POST/GET)")

&#x20;   Rel(backend, db, "Odczytuje i zapisuje encje", "SQL / SQLAlchemy")

```



\---



\## 2. Styl architektoniczny i stos technologiczny



\### 2.1. Styl architektoniczny

System wykorzystuje \*\*architekturę warstwową (Layered Architecture)\*\* z wyraźnym rozdzieleniem odpowiedzialności w strukturze katalogów aplikacji:

1\. \*\*Warstwa prezentacji (`app/routes/` oraz szablony HTML/Bootstrap):\*\* odbiera żądania HTTP, weryfikuje uprawnienia sesji, waliduje dane wejściowe z formularzy i zwraca widoki HTML lub odpowiedzi JSON.

2\. \*\*Warstwa logiki biznesowej (`app/services/`):\*\* realizuje reguły domenowe (np. przeliczanie stanów magazynowych przy przyjęciu i wydaniu, blokada wydania powyżej dostępnego stanu, hashowanie haseł). Jest niezależna od frameworka webowego, co umożliwia jej bezpośrednie testowanie jednostkowe.

3\. \*\*Warstwa dostępu do danych (`app/models/`):\*\* definiuje encje i relacje bazodanowe za pomocą ORM SQLAlchemy oraz odpowiada za trwałość zapisu w bazie SQLite.



\### 2.2. Stos technologiczny z uzasadnieniem

\* \*\*Python 3.12 + Flask:\*\* lekki mikroframework zapewniający pełną kontrolę nad strukturą warstwową bez narzutu zbędnych modułów, idealny dla małego zespołu.

\* \*\*HTML5 + Bootstrap 5 + Jinja2 / JavaScript:\*\* renderowanie widoków po stronie serwera (SSR) eliminuje konieczność utrzymywania osobnego projektu SPA i skraca czas wytwarzania MVP.

\* \*\*SQLite + SQLAlchemy:\*\* plikowa relacyjna baza danych nie wymaga uruchamiania zewnętrznego serwera DB (ułatwia uruchomienie jednym poleceniem na czystym środowisku), a SQLAlchemy zapewnia bezpieczne zapytania i czytelne relacje.

\* \*\*pytest + pytest-cov + ruff:\*\* narzędzia zapewniające automatyczne testy jednostkowe i integracyjne (min. 60% pokrycia logiki) oraz jednolity styl kodu.



\---



\## 3. Model danych (ERD)

\*(Sekcja uzupełniana wspólnie z zadaniem S1-10 – diagram ERD obejmujący encje: `User`, `Product`, `Category`, `Supplier`, `InventoryMovement` oraz ich klucze główne i obce).\*



\---



\## 4. Specyfikacja interfejsów i diagramy sekwencji (Zadanie S1-08)



\### 4.1. Specyfikacja interfejsów warstwy prezentacji (Endpointy / Trasy)



| Metoda | Ścieżka | Rola | Dane wejściowe | Odpowiedź / Rezultat |

| :--- | :--- | :--- | :--- | :--- |

| `GET` | `/api/health` | Publiczny | Brak | `200 OK` – JSON `{"status": "ok"}` |

| `GET, POST` | `/login` | Publiczny | `username`, `password` | Utworzenie sesji i przekierowanie na `/` lub `401` z komunikatem błędu |

| `POST` | `/logout` | Zalogowany | Token sesji | Zakończenie sesji i przekierowanie na `/login` |

| `GET` | `/products` | Admin, Pracownik | Filtry opcjonalne (`q`, `category\_id`) | Lista produktów z aktualnym stanem magazynowym |

| `GET, POST` | `/products/new` | Admin | `name`, `sku`, `category\_id`, `supplier\_id`, `min\_stock` | Zapis nowego produktu w bazie lub błędy walidacji |

| `GET, POST` | `/products/<id>/edit` | Admin | Zaktualizowane pola produktu | Aktualizacja rekordu produktu i przekierowanie na `/products` |

| `POST` | `/products/<id>/delete` | Admin | `id` produktu | Usunięcie / dezaktywacja produktu z aktywnej ewidencji |

| `POST` | `/movements/in` | Admin, Pracownik | `product\_id`, `quantity` (> 0), `note` | Rejestracja przyjęcia (PZ) i zwiększenie `stock\_quantity` |

| `POST` | `/movements/out` | Admin, Pracownik | `product\_id`, `quantity` (> 0), `note` | Rejestracja wydania (WZ) i zmniejszenie stanu (lub błąd braku towaru) |



\### 4.2. Diagramy sekwencji UML



\#### Przypadek użycia 1: Logowanie użytkownika (`US-01`)



```mermaid

sequenceDiagram

&#x20;   actor U as Użytkownik

&#x20;   participant R as AuthRoute (/login)

&#x20;   participant S as AuthService

&#x20;   participant M as UserModel (SQLite)



&#x20;   U->>R: POST /login (login, hasło)

&#x20;   R->>R: Walidacja pustych pól formularza

&#x20;   R->>S: authenticate(login, hasło)

&#x20;   S->>M: find\_by\_username(login)

&#x20;   M-->>S: Obiekt User (lub None)

&#x20;   S->>S: Weryfikacja hash hasła (check\_password\_hash)

&#x20;   alt Poprawne dane

&#x20;       S-->>R: Zwraca obiekt User (z rolą)

&#x20;       R->>R: Zapisuje user\_id i role w sesji

&#x20;       R-->>U: Redirect 302 -> /products

&#x20;   else Błędne dane

&#x20;       S-->>R: Rzuca AuthError

&#x20;       R-->>U: Renderuje formularz z komunikatem błędu

&#x20;   end

```



\#### Przypadek użycia 2: Wydanie towaru z magazynu – WZ (`US-09`)



```mermaid

sequenceDiagram

&#x20;   actor P as Pracownik / Admin

&#x20;   participant R as MovementRoute (/movements/out)

&#x20;   participant S as InventoryService

&#x20;   participant PM as ProductModel

&#x20;   participant MM as MovementModel



&#x20;   P->>R: POST /movements/out (product\_id, quantity)

&#x20;   R->>R: Walidacja typu i quantity > 0

&#x20;   R->>S: register\_issue(product\_id, quantity, user\_id)

&#x20;   S->>PM: get\_by\_id(product\_id)

&#x20;   PM-->>S: Product (current\_stock)

&#x20;   alt current\_stock >= quantity

&#x20;       S->>PM: update\_stock(current\_stock - quantity)

&#x20;       S->>MM: create\_movement(type="OUT", quantity, user\_id)

&#x20;       S-->>R: Sukces operacji

&#x20;       R-->>P: Redirect 302 -> /products (komunikat sukcesu)

&#x20;   else current\_stock < quantity

&#x20;       S-->>R: Rzuca InsufficientStockError

&#x20;       R-->>P: Renderuje formularz z błędem ("Niewystarczający stan magazynowy")

&#x20;   end

```



\---



\## 5. Zapisy decyzji architektonicznych – ADR (Zadanie S1-09)



\### ADR-01: Wybór bazy danych SQLite z ORM SQLAlchemy

\* \*\*Kontekst:\*\* Aplikacja wymaga trwałego przechowywania danych dla minimum 3 powiązanych encji oraz uruchomienia projektu na czystym środowisku przez prowadzącego bez skomplikowanej konfiguracji.

\* \*\*Decyzja:\*\* Zastosowanie relacyjnej bazy danych SQLite zarządzanej przez bibliotekę SQLAlchemy.

\* \*\*Rozważane alternatywy:\*\* PostgreSQL oraz MySQL uruchamiane jako osobne usługi lub kontenery.

\* \*\*Konsekwencje:\*\*

&#x20; \* \*Pozytywne:\* Brak konieczności instalowania i konfigurowania zewnętrznego serwera bazy danych, błyskawiczne testy integracyjne w pamięci (`sqlite:///:memory:`), łatwe przenoszenie środowiska.

&#x20; \* \*Negatywne:\* Ograniczona współbieżność zapisu przy dużym ruchu (akceptowalne w skali małego sklepu detalicznego).



\### ADR-02: Zastosowanie architektury warstwowej w aplikacji Flask

\* \*\*Kontekst:\*\* Wymagania projektowe nakazują oddzielenie logiki biznesowej od warstwy prezentacji i dostępu do danych oraz osiągnięcie minimum 60% pokrycia testami jednostkowymi logiki biznesowej.

\* \*\*Decyzja:\*\* Podział kodu na trzy niezależne warstwy: `routes` (kontrolery HTTP), `services` (logika biznesowa) oraz `models` (encje bazodanowe).

\* \*\*Rozważane alternatywy:\*\* Umieszczanie zapytań do bazy i walidacji bezpośrednio w funkcjach widoku Flaska.

\* \*\*Konsekwencje:\*\*

&#x20; \* \*Pozytywne:\* Możliwość pisania szybkich i izolowanych testów jednostkowych dla reguł magazynowych (np. blokady ujemnych stanów), łatwiejszy podział pracy w 4-osobowym zespole.

&#x20; \* \*Negatywne:\* Większa liczba plików i konieczność przekazywania danych między warstwami.



\### ADR-03: Interfejs webowy w technologii Server-Side Rendering (HTML + Bootstrap)

\* \*\*Kontekst:\*\* Zespół musi dostarczyć działające MVP z walidacją danych wejściowych w czasie 3 sprintów, pracując w stosie Python + Flask.

\* \*\*Decyzja:\*\* Wykorzystanie szablonów Jinja2 połączonych z biblioteką Bootstrap 5 i lekkim JavaScriptem zamiast budowania osobnego frontendu typu SPA.

\* \*\*Rozważane alternatywy:\*\* Osobna aplikacja kliencka w React lub Vue komunikująca się przez REST API.

\* \*\*Konsekwencje:\*\*

&#x20; \* \*Pozytywne:\* Jedno spójne repozytorium i pojedynczy proces uruchomieniowy (`python run.py`), brak problemów z konfiguracją CORS, szybsze wdrożenie widoków formularzy.

&#x20; \* \*Negatywne:\* Przeładowanie strony przy wykonywaniu operacji zapisu (akceptowalne dla aplikacji biurowo-magazynowej).



\---



\## 6. Realizacja wymagań niefunkcjonalnych

\* \*\*Bezpieczeństwo haseł i sekretów:\*\* Hasła użytkowników są hashowane przed zapisem do bazy za pomocą funkcji `generate\_password\_hash` z biblioteki `werkzeug.security`. Klucze konfiguracyjne (`SECRET\_KEY`, ścieżka bazy) są wczytywane ze zmiennych środowiskowych (`.env`), a plik `.env` jest wykluczony z repozytorium przez `.gitignore`.

\* \*\*Kontrola dostępu (Autoryzacja):\*\* Dostęp do tras administracyjnych (dodawanie, edycja i usuwanie produktów) jest chroniony dekoratorami sprawdzającymi zalogowanie oraz rolę `admin` w sesji użytkownika.

\* \*\*Walidacja danych i użyteczność:\*\* Formularze posiadają walidację po stronie przeglądarki (atrybuty HTML5) oraz po stronie serwera (weryfikacja typów, unikalności kodu SKU, dodatnich ilości), zwracając czytelne komunikaty błędów bezpośrednio przy formularzu.

\* \*\*Wydajność i niezawodność:\*\* Indeksowanie kluczowych kolumn (`sku`, `username`) oraz obsługa transakcji w SQLAlchemy zapewniają spójność stanów magazynowych nawet w przypadku przerwania operacji lub restartu aplikacji.

