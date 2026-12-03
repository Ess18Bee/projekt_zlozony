# StoreFlow – System zarządzania stanami magazynowymi

Aplikacja internetowa wspierająca małe sklepy detaliczne w ewidencjonowaniu produktów, kontrolowaniu stanów magazynowych oraz obsłudze przyjęć (PZ) i wydań (WZ) towaru.

## Zespół projektowy i role Scrum

* **Jakub Osmenda** – Product Owner & Developer
* **Kacper Dzierwa** – Scrum Master & Developer
* **Kamil Chmiel** – Developer & Interesariusz (symulacja roli właściciela sklepu)
* **Sebastian Batko** – Developer & DevOps

## Architektura projektu

Projekt wykorzystuje architekturę warstwową:
* `app/routes/` – warstwa prezentacji (endpointy REST API, walidacja żądań).
* `app/services/` – warstwa logiki biznesowej (reguły magazynowe, obsługa PZ/WZ).
* `app/models/` – warstwa dostępu do danych (encje i relacje bazodanowe).

## Model danych (Diagram ERD)

```mermaid
erDiagram
    USERS ||--o{ STOCK_MOVEMENTS : "rejestruje (1:N)"
    CATEGORIES ||--o{ PRODUCTS : "grupuje (1:N)"
    SUPPLIERS ||--o{ PRODUCTS : "dostarcza (1:N)"
    PRODUCTS ||--o{ STOCK_MOVEMENTS : "dotyczy (1:N)"

    USERS {
        int id PK
        string username UK "NOT NULL, unikalny login"
        string password_hash "NOT NULL, hash hasła"
        string role "NOT NULL, 'admin' lub 'employee'"
        datetime created_at "NOT NULL"
    }

    CATEGORIES {
        int id PK
        string name UK "NOT NULL, unikalna nazwa"
        string description "NULL, opis kategorii"
    }

    SUPPLIERS {
        int id PK
        string name "NOT NULL, nazwa dostawcy"
        string email "NULL, e-mail kontaktowy"
        string phone "NULL, telefon"
    }

    PRODUCTS {
        int id PK
        string name "NOT NULL, nazwa produktu"
        string sku UK "NULL, kod magazynowy"
        int quantity "NOT NULL, default 0"
        int min_quantity "NOT NULL, próg alertu, default 0"
        string unit "NOT NULL, default 'szt.'"
        int category_id FK "NOT NULL -> categories.id"
        int supplier_id FK "NOT NULL -> suppliers.id"
        datetime created_at "NOT NULL"
    }

    STOCK_MOVEMENTS {
        int id PK
        int product_id FK "NOT NULL -> products.id"
        int user_id FK "NOT NULL -> users.id"
        string movement_type "NOT NULL, 'IN' lub 'OUT'"
        int quantity "NOT NULL, ilość > 0"
        string note "NULL, uwagi do operacji"
        datetime created_at "NOT NULL"
    }
```


## Instrukcja uruchomienia lokalnego

### Wymagania wstępne
* Python 3.11+

### Kroki uruchomienia

1. Sklonuj repozytorium i wejdź do katalogu projektu:
   ```bash
   git clone [https://github.com/Ess18Bee/projekt_zlozony.git](https://github.com/Ess18Bee/projekt_zlozony.git)
   cd projekt_zlozony
