{
    'name': 'NCF Dominicana',
    'version': '18.0.1.0.0',
    'category': 'Accounting',
    'summary': 'Agregar campo NCF manual en facturas',
    'description': """
        Permite introducir manualmente el Número de Comprobante Fiscal (NCF)
        en las facturas mientras están en estado borrador.
    """,
    'author': 'Tu Empresa',
    'depends': ['account'],
    'data': [
        'views/account_move_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
