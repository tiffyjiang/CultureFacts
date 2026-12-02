# Culture Facts - Functional Requirements

Culture Facts is a software application that provides users with interesting and educational facts about different cultures from around the world.

- The app stores a built-in collection of culture facts for at least 10 countries, with at least 3 facts per country. Each fact has a category: food, festivals, traditions, language, or etiquette.
- Users can see a list of all available countries, sorted alphabetically.
- Users can pick a country and see all of its facts. Country names are case-insensitive, and an unknown country returns an empty list.
- Users can see the list of all fact categories.
- Users can filter facts by category across all countries.
- Users can get a random fact, optionally limited to one country or one category.
- Users can search facts by keyword (case-insensitive) and see each matching fact with its country.
- Users can add a new fact to a country. Empty fact text or an invalid category is rejected with an error.
- Users can take a quiz question: the app shows a fact and four country options, one of which is correct, and checks the user's answer.