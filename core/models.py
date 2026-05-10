from django.db import models
# SWAPI uses url as the canonical identifier for all resources, as every entity includes a unique URL field and all inter-resource relationships are represented using URL references.
# Records without a valid canonical url should not exist in the system. 
# Defined the bare minimum non nullable fields on each model (url, name or title).
# The display_order field is an extra fields that ensures the order of the objects is the same as in the SWAPI response. 
# I used display_order in the abstract model, because most db tables could benefit from that. if not needed, can just be null.
# Manually defined the through models. Most of the time the default through model is not enough and requires customizations (i.e. display_order)

# Shortcut for unique contraint, to ensure db integrity
def get_unique_constraint(fields):
    return models.UniqueConstraint(
        fields=fields,
        name='unique_{}'.format('_'.join(fields))
    )

# Abstract model with fields and methods that are frequently used in other models (DRY principal)
class AbstractSwapiModel(models.Model):
    url = models.URLField(unique=True)
    created = models.DateTimeField(null=True)
    edited = models.DateTimeField(null=True)
    display_order = models.IntegerField(default=0)
    
    class Meta:
        abstract = True
        ordering = ['display_order']
    
    def __str__(self):
        if hasattr(self, 'name'):
            return getattr(self, 'name')
        if hasattr(self, 'title'):
            return getattr(self, 'title')
        return ''
    
    # Unique identifier for SWAPI
    @classmethod
    def get_swapi_unique_field(cls):
        return 'url'
    
     # Fields that can be updated by a new db import.
    @classmethod
    def get_swapi_update_excluded_fields(cls):
        return ['id', 'url']
    
    # Fields that can be updated by a new db import. Should be overidden in case fields are added/excluded from update.
    @classmethod
    def get_swapi_update_fields(cls):
        return [field.name for field in cls._meta.fields if not field.name in cls.get_swapi_update_excluded_fields()]

class Character(AbstractSwapiModel):
    name = models.CharField(max_length=255)
    height = models.CharField(max_length=255, null=True)
    mass = models.CharField(max_length=255, null=True)
    hair_color = models.CharField(max_length=255, null=True)
    skin_color = models.CharField(max_length=255, null=True)
    eye_color = models.CharField(max_length=255, null=True)
    birth_year = models.CharField(max_length=255, null=True)
    gender = models.CharField(max_length=255, null=True)
    homeworld = models.URLField(null=True)
    films = models.ManyToManyField('core.Film', through='core.CharacterFilm')
    starships = models.ManyToManyField('core.Starship', through='core.CharacterStarship')
    vehicles = models.JSONField(default=list)
    species = models.JSONField(default=list)
    
class Starship(AbstractSwapiModel):
    name = models.CharField(max_length=255)
    model = models.CharField(max_length=255, null=True)
    manufacturer = models.CharField(max_length=255, null=True)
    cost_in_credits = models.CharField(max_length=255, null=True)
    length = models.CharField(max_length=255, null=True)
    max_atmosphering_speed = models.CharField(max_length=255, null=True)
    crew = models.CharField(max_length=255, null=True)
    passengers = models.CharField(max_length=255, null=True)
    cargo_capacity = models.CharField(max_length=255, null=True)
    consumables = models.CharField(max_length=100)
    hyperdrive_rating = models.CharField(max_length=50)
    mglt = models.CharField(max_length=50)
    starship_class = models.CharField(max_length=100)
    pilots = models.JSONField(default=list)
    films = models.ManyToManyField('core.Film', through='core.FilmStarship')
    
class Film(AbstractSwapiModel):
    title = models.CharField(max_length=255)
    episode_id = models.IntegerField(null=True)
    opening_crawl = models.TextField(null=True)
    director = models.CharField(max_length=255, null=True)
    producer = models.CharField(max_length=255, null=True)
    release_date = models.DateField(null=True)
    starships = models.ManyToManyField('core.Starship', through='core.FilmStarship')
    characters = models.ManyToManyField('core.Character', through='core.CharacterFilm')
    planets = models.JSONField(default=list)
    vehicles = models.JSONField(default=list)
    species = models.JSONField(default=list)

class CharacterFilm(models.Model):
    character = models.ForeignKey('core.Character', on_delete=models.CASCADE, related_name='character_films')
    film = models.ForeignKey('core.Film', on_delete=models.CASCADE, related_name='film_characters')
    display_order_character = models.IntegerField(default=0, verbose_name="The order of this object when in character's films")
    display_order_film = models.IntegerField(default=0, verbose_name="The order of this object when in film's characters")
    
    class Meta:
        constraints = [get_unique_constraint(['character', 'film'])]
        
class FilmStarship(models.Model):
    film = models.ForeignKey('core.Film', on_delete=models.CASCADE, related_name='film_starships')
    starship = models.ForeignKey('core.Starship', on_delete=models.CASCADE, related_name='starship_films')
    display_order_film = models.IntegerField(default=0, verbose_name="The order of this object when in film's starships")
    display_order_starship = models.IntegerField(default=0, verbose_name="The order of this object when in starships's films")
    
    class Meta:
        constraints = [get_unique_constraint(['film', 'starship'])]
        
class CharacterStarship(models.Model):
    character = models.ForeignKey('core.Character', on_delete=models.CASCADE, related_name='character_starships')
    starship = models.ForeignKey('core.Starship', on_delete=models.CASCADE, related_name='starship_characters')
    display_order_character = models.IntegerField(default=0, verbose_name="The order of this object when in character's starships")
    display_order_starship = models.IntegerField(default=0, verbose_name="The order of this object when in starship's characters")
    
    class Meta:
        constraints = [get_unique_constraint(['character', 'starship'])]

    
    
    
    
    