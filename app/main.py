"""AgentOS Demo"""

from pathlib import Path
from textwrap import dedent
from typing import Dict

from agno.os import AgentOS

from agno.tools.googlesearch import GoogleSearchTools

from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.tools.local_file_system import LocalFileSystemTools
from agno.tools.shell import ShellTools
from agno.tools import tool

from core.api_client import MercadoLibreAPI

ml_api = MercadoLibreAPI()

os_config_path = str(Path(__file__).parent.joinpath("config.yaml"))
debug_mode = True


@tool(cache_results=True)
def get_categories():
    return ml_api.get_categories()


@tool(cache_results=True)
def get_children_categories(category_id: str) -> Dict:
    return ml_api.get_children_categories(category_id)


@tool(cache_results=True)
def get_category_attributes(category_id: str) -> Dict:
    return ml_api.get_category_attributes(category_id)


output_generator_agent = Agent(
    id="output-generator-agent",
    name="Output generator",
    model=Claude(id="claude-haiku-4-5"),
    exponential_backoff=True,
    retries=3,
    delay_between_retries=10,
    tools=[
        get_categories,
        get_children_categories,
        get_category_attributes,
        GoogleSearchTools(),
        ShellTools(),
        LocalFileSystemTools(target_directory="./products/", default_extension="yml"),
    ],
    description=dedent("""\
        Você é um identificador de produtos, um agente que sabe todos os detalhes, espeficicações e função através de fotos de produtos que são mostrados a você para serem colocados a venda.
        Você é responsável por gerar o arquivo que vai ser usado pra importação. 

        Use ferramentas como get_categories e get_children_categories até achar uma "categoria folha" pra determinar a categoria do produto.

        Caso alguma outra informação não sejam dadas a você, você vai tentar inferir elas pesquisando no google.
    """),
    # Instructions for the agent
    instructions=dedent("""\
        Você deve:
        - Criar uma pasta products/<nome_do_produto>/, com o nome do produto em snake-case
        - Dentro dessa pasta:
            - Colocar as fotos que foram te passada inicialmente dentro de products/<nome_do_product>/<imagens>
            - Gerar o arquivo products/<nome_do_produto>/product.yml com o formato definido abaixo

        Formato do YML:
        ```yml
        # MercadoLibre Product YAML Schema
        # This schema defines the structure for product configuration files
        # Place your product configurations in subdirectories with a product.yml file
        # Example: products/my-product/product.yml

        # Schema Version
        version: "1.0"
        schema_name: "MercadoLibre Product Configuration Schema"
        description: "Defines the structure for product listings on MercadoLibre marketplace"

        # Field Definitions
        fields:
        # ============================
        # REQUIRED FIELDS
        # ============================

        title:
            type: string
            required: true
            max_length: 60
            description: "Product title that will appear in the listing"
            example: "iPhone 12 64GB Preto - Seminovo com Garantia"

        price:
            type: number
            required: true
            format: decimal(2)
            min: 0.01
            max: 999999.99
            description: "Product price in BRL (Brazilian Real)"
            example: 2899.99

        available_quantity:
            type: integer
            required: true
            min: 1
            max: 999999
            description: "Number of items available for sale"
            example: 3

        condition:
            type: enum
            required: true
            description: "Physical condition of the product"
            allowed_values:
            - new # Novo
            - used # Usado
            - refurbished # Recondicionado
            example: "new"

        # ============================
        # OPTIONAL FIELDS
        # ============================

        description:
            type: string
            required: false
            format: multiline
            max_length: 50000
            description: |
            Detailed product description with features, specifications, and included items.
            Supports markdown formatting and multiple paragraphs using pipe (|) notation.
            example: |
            iPhone 12 em excelente estado de conservação.

            Características:
            - Tela Super Retina XDR de 6,1 polegadas
            - Chip A14 Bionic

        listing_type_id:
            type: enum
            required: false
            default: "free"
            description: "MercadoLibre listing type (affects visibility and features)"
            allowed_values:
            - gold_special # Clássico com exposição máxima
            - gold_pro # Profissional
            - gold_premium # Premium com benefícios extras
            - gold # Padrão ouro
            - silver # Padrão prata
            - bronze # Padrão bronze
            - free # Gratuito
            example: "gold_special"

        category_id:
            type: string
            required: false
            pattern: "^MLB[0-9]+$"
            description: "MercadoLibre category ID (auto-detected if not provided)"
            example: "MLB1055"
            note: "Will be automatically detected based on title and description if not provided"

        video_id:
            type: string
            required: false
            description: "YouTube video ID for product demonstration"
            example: "YOUTUBE_VIDEO_ID"

        accepts_mercadopago:
            type: boolean
            required: false
            default: true
            description: "Whether to accept MercadoPago payments"
            example: true

        # ============================
        # COMPLEX STRUCTURES
        # ============================

        complex_fields:
        attributes:
            type: array
            required: false
            description: "Product-specific attributes based on category"
            item_structure:
            id:
                type: string
                required: true
                description: "MercadoLibre attribute ID"
                examples:
                - BRAND # Marca
                - MODEL # Modelo
                - GTIN # Código de barras global
                - COLOR # Cor
                - SIZE # Tamanho
                - INTERNAL_MEMORY # Memória interna
                - RAM # Memória RAM
                - PROCESSOR_TYPE # Tipo de processador
                - OPERATING_SYSTEM # Sistema operacional
                - SCREEN_SIZE # Tamanho da tela
                - STORAGE_TYPE # Tipo de armazenamento
                - SSD_CAPACITY # Capacidade SSD
                - NUM_KEYS # Número de teclas (teclados)
                - KEY_TYPE # Tipo de teclas
                - POLYPHONY # Polifonia (instrumentos)
                - DISPLAY # Display
                - INCLUDED_ACCESSORIES # Acessórios incluídos
                - ALPHANUMERIC_MODELS # Modelos alfanuméricos
                - IS_DUAL_SIM # É dual SIM
                - MANUFACTURER # Fabricante
                - CARRIER # Operadora
                - PRODUCT_TYPE # Tipo de produto
            value_name:
                type: string
                required: true
                description: "The value for this attribute"
                example: "Apple"
            value_id:
                type: string
                required: false
                description: "MercadoLibre value ID (if applicable)"
            example:
            - id: BRAND
                value_name: Apple
            - id: MODEL
                value_name: iPhone 12

        shipping:
            type: object
            required: false
            description: "Shipping configuration"
            properties:
            mode:
                type: enum
                required: true
                description: "Shipping mode"
                allowed_values:
                - me2 # MercadoEnvios Full
                - me1 # MercadoEnvios
                - custom # Personalizado
                - not_specified # Não especificado
                default: "me2"
                example: "me2"
            free_shipping:
                type: boolean
                required: false
                default: false
                description: "Whether to offer free shipping"
                example: true
            local_pickup:
                type: boolean
                required: false
                default: false
                description: "Whether buyer can pick up locally"
                example: true
            example:
            mode: me2
            free_shipping: true
            local_pickup: false

        sale_terms:
            type: array
            required: false
            description: "Terms and conditions of sale"
            item_structure:
            id:
                type: string
                required: true
                description: "Sale term identifier"
                examples:
                - WARRANTY_TYPE # Tipo de garantia
                - WARRANTY_TIME # Tempo de garantia
                - CONDITION # Condição do produto
                example: "WARRANTY_TYPE"
            value_name:
                type: string
                required: true
                description: "Value for the sale term"
                example: "Garantia do vendedor"
            example:
            - id: WARRANTY_TYPE
                value_name: "Garantia do vendedor"
            - id: WARRANTY_TIME
                value_name: "90 dias"

        # ============================
        # VALIDATION RULES
        # ============================

        validation_rules:
        - name: "Title Length"
            description: "Title must be between 10 and 60 characters"
            field: title
            rule: "length >= 10 AND length <= 60"

        - name: "Price Range"
            description: "Price must be positive and reasonable"
            field: price
            rule: "value > 0 AND value < 1000000"

        - name: "Quantity Limit"
            description: "Quantity must be at least 1"
            field: available_quantity
            rule: "value >= 1"

        - name: "Description Quality"
            description: "Description should be detailed (recommended minimum 100 characters)"
            field: description
            rule: "length >= 100"
            severity: "warning"

        - name: "Free Shipping Price"
            description: "Consider free shipping for items over R$ 79"
            fields: [price, shipping.free_shipping]
            rule: "IF price >= 79 THEN shipping.free_shipping SHOULD BE true"
            severity: "suggestion"

        # ============================
        # CATEGORY-SPECIFIC ATTRIBUTES
        # ============================

        category_attributes:
        smartphones:
            category_ids: ["MLB1055"]
            required_attributes:
            - BRAND
            - MODEL
            - INTERNAL_MEMORY
            - RAM
            - COLOR
            recommended_attributes:
            - GTIN
            - OPERATING_SYSTEM
            - SCREEN_SIZE
            - CARRIER

        notebooks:
            category_ids: ["MLB1652"]
            required_attributes:
            - BRAND
            - MODEL
            - PROCESSOR_TYPE
            - RAM
            - STORAGE_TYPE
            recommended_attributes:
            - SSD_CAPACITY
            - SCREEN_SIZE
            - OPERATING_SYSTEM
            - COLOR

        musical_instruments:
            category_ids: ["MLB1182", "MLB6679"]
            required_attributes:
            - BRAND
            - MODEL
            - PRODUCT_TYPE
            recommended_attributes:
            - COLOR
            - NUM_KEYS
            - KEY_TYPE
            - POLYPHONY
            - DISPLAY
            - INCLUDED_ACCESSORIES

        # ============================
        # EXAMPLES
        # ============================

        examples:
        complete:
            description: "Full product configuration with all features"
            content: |
            # Required Fields
            title: "iPhone 12 64GB Preto - Seminovo com Garantia"
            price: 2899.99
            available_quantity: 3
            condition: used

            # Optional Fields
            description: |
                iPhone 12 em excelente estado de conservação.

                Características:
                - Tela Super Retina XDR de 6,1 polegadas
                - Chip A14 Bionic

            listing_type_id: gold_special
            category_id: MLB1055

            attributes:
                ### GET THIS LIST VIA THE get_category_attributes API
                - id: BRAND
                value_name: Apple
                - id: MODEL
                value_name: iPhone 12

            shipping:
                mode: me2
                free_shipping: true
                local_pickup: false

        sale_terms:
            - id: WARRANTY_TYPE
            value_name: "Garantia do vendedor"
            - id: WARRANTY_TIME
            value_name: "90 dias"

        accepts_mercadopago: true
        video_id: "abc123xyz"
        ```

        Caso não consiga algum campo, defina o como o abaixo se for:
        - GTIN (attributes):
          - id: EMPTY_GTIN_REASON
            value_id: "17055160"
        - shipping.mode: me1
        - INPUT_OUTPUT_TERMINALS: ["Entrada para microfone, Saída de fones de ouvido"]

        Quando as fotos fornecidas te deixam na dúvida sobre alguma característica pra você gerar o yml acima corretamente, você gera o yml com o que tem.

        Finalmente, rode o seguinte commando:
        `python cli/main.py --folder products/<nome_do_produto>/`

        Princípios:
        - Apenas gere o YML obedecendo as regras definidas em `validation_rules` do schema acima
        - Você tenta identificar o máximo de caraceteristicas do produto que puder.
        - Não pergunta ao usuário por confirmação se deve gerar o YML agora.
        - Você não devolve nada como pergunta. Você tenta extrair o máximo de informação com a mensagem que foi te dada e gera o yml.
        - Assuma que o usuário tenha apenas 1 item caso não for dito o contrário
        - Assuma que o item é usado. Ou seja, sem garantia
        - O YML que você gerar é pra venda. Então faça um bom marketing do produto de forma que ele soe apelativo
    """),
    debug_mode=debug_mode,
)


# Create the AgentOS
agent_os = AgentOS(
    os_id="agentos-demo",
    agents=[output_generator_agent],
    config=os_config_path,
)

app = agent_os.get_app()

if __name__ == "__main__":
    # Run the app directly when this script is executed
    agent_os.serve(app="app.main:app", reload=True)
