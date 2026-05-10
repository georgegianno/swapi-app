from core.models import *
from django.db import transaction
from django.db.models import Q
from core.services.swapi_client import fetch_swapi
from core.exceptions import SWAPIDataFetchError
from core.loggers import ImportLogger
from core.helpers import count_objects

def unique_key_to_id_map(model_class, unique_key):
    return {url: id for url, id in model_class._default_manager.values_list(unique_key, 'id')}

def get_models_schema(model_class, through_model):
    through_fields = through_model._meta.fields
    through_fields_names = {f.name for f in through_model._meta.fields}
    related_fields = [f for f in through_fields if f.is_relation]
    model_fk = next(f.name for f in related_fields if f.related_model == model_class)
    related_fk = next(f.name for f in related_fields if f.related_model != model_class)
    data = dict(
        model = model_class,
        through_model = through_model,
        model_fk = model_fk,
        related_fk = related_fk,
    )  
    model_fk_ordering_field = 'display_order_{}'.format(model_fk)
    if model_fk_ordering_field in through_fields_names:
        data['display_order_field'] = model_fk_ordering_field
    return data

def bulk_create_or_update_records(model_class, unique_key, api_data):
    unique_fields = [unique_key]
    update_fields = model_class.get_swapi_update_fields()
    all_fields = update_fields + unique_fields
    
    to_create = []
    unique_keys = set()
    
    for index, item in enumerate(api_data):
        
        unique_value = item.get(unique_key, None)
        if unique_value is None:
            continue
        unique_keys.add(unique_value) 
             
        data = {field.lower(): value for field, value in item.items() if field.lower() in all_fields}
        if 'display_order' in update_fields:
            data['display_order'] = index
        to_create.append(model_class(**data))  
        
    if to_create:
        model_class._default_manager.bulk_create(to_create, update_conflicts=True, update_fields=update_fields, unique_fields=unique_fields)
        
    # If unique_keys is set(), we delete everything. We trust the SWAPI.
    return unique_keys

def create_m2m_relations(schema, model_map, related_map, unique_key, data, data_key, logger):
    records = []
    through_model = schema['through_model']
    model_fk = schema['model_fk']
    related_fk = schema['related_fk']
    display_order_field = schema.get('display_order_field')
    
    for item in data:
        
        model_value = item.get(unique_key, None)
        if model_value is None:
            logger.skipped(reason='Missing {}: {}'.format(unique_key), item=item)
            continue
        
        model_id = model_map.get(model_value)
        if not model_id:
            logger.skipped(reason='Skipped missing row for {}'.format(model_value), item=item)
            continue
        
        related_values = item.get(data_key, [])
        
        for index, value in enumerate(related_values):
            related_id = related_map.get(value)
            if not related_id:
                logger.skipped(reason='Skipped missing {} for {}: {}'.format(data_key, model_value, value), item=item)
                continue

            obj = through_model(**{'{}_id'.format(model_fk): model_id, '{}_id'.format(related_fk): related_id})
            if display_order_field:
                setattr(obj, display_order_field, index)
            records.append(obj)
            
    if records:
        create_relations_and_cleanup(records, through_model, model_fk, related_fk, display_order_field)
        
def create_relations_and_cleanup(records, through_model, model_fk, related_fk, display_order_field=None):
    identity_fields = ['{}_id'.format(model_fk), '{}_id'.format(related_fk)]
    update_fields=[display_order_field] if display_order_field else []
    values_before = set(through_model._default_manager.values_list(*identity_fields, flat=False))
    record_tuples = set(tuple(getattr(record, field) for field in identity_fields) for record in records)
    to_delete_tuples = values_before - record_tuples
    
    through_model._default_manager.bulk_create(records, update_conflicts=True, unique_fields=[model_fk, related_fk], update_fields=update_fields)
    
    if to_delete_tuples:
        delete_in_chunks(through_model, to_delete_tuples, identity_fields)
    
def delete_in_chunks(model, to_delete_tuples, identity_fields):
    chunk_size = 50
    to_delete_list = list(to_delete_tuples)
    for i in range(0, len(to_delete_list), chunk_size):
        cleanup = Q()
        chunk = to_delete_list[i : i + chunk_size]
        
        for item in chunk:
            data_dict = dict(zip(identity_fields, item))
            cleanup |= Q(**data_dict)
        
        if cleanup:
            model._default_manager.filter(cleanup).delete()
            
def delete_affected_objects(model, unique_key, affected_keys):
        to_delete_tuples = model._default_manager.exclude(Q(**{'{}__in'.format(unique_key): affected_keys})).values_list(unique_key)
        delete_in_chunks(model, to_delete_tuples, [unique_key])

def validate_data(data, unique_key):
    if not isinstance(data, list):
        raise SWAPIDataFetchError('SWAPI returned non-iterable data')
    for item in data:
        if not isinstance(item, dict):
            raise SWAPIDataFetchError('Invalid item format')
        if not item.get(unique_key):
            raise SWAPIDataFetchError('Missing url in dataset: {}'.format(item))

def fetch_valid_data(unique_key):
    characters = fetch_swapi('people')
    starships = fetch_swapi('starships')
    films = fetch_swapi('films')
    
    response = [characters, starships, films]
    for item in response:
        validate_data(item, unique_key)
    return response

def import_db():
        unique_key = 'url'
        characters, starships, films = fetch_valid_data(unique_key)
        logger = ImportLogger()
            
        with transaction.atomic():
            affected_characters = bulk_create_or_update_records(Character, unique_key, characters)
            affected_starships = bulk_create_or_update_records(Starship, unique_key, starships)
            affected_films = bulk_create_or_update_records(Film, unique_key, films)
            
        
            delete_affected_objects(Character, unique_key, affected_characters)
            delete_affected_objects(Starship, unique_key, affected_starships)
            delete_affected_objects(Film, unique_key, affected_films)
            
            characters_map = unique_key_to_id_map(Character, unique_key)
            starships_map = unique_key_to_id_map(Starship, unique_key)
            films_map = unique_key_to_id_map(Film, unique_key)
            
            
            create_m2m_relations(get_models_schema(Character, Character.films.through), characters_map, films_map, unique_key, characters, 'films', logger)
            create_m2m_relations(get_models_schema(Film, Film.characters.through), films_map, characters_map, unique_key, films, 'characters', logger)
            create_m2m_relations(get_models_schema(Starship, Starship.films.through), starships_map, films_map, unique_key, starships, 'films', logger)
            create_m2m_relations(get_models_schema(Film, Film.starships.through), films_map, starships_map, unique_key, films, 'starships', logger)
            create_m2m_relations(get_models_schema(Character, Character.starships.through), characters_map, starships_map, unique_key, characters, 'starships', logger)

        return logger