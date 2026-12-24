from setuptools import setup

name = 'turtle_artist'
setup(
    name=name, version='0.1.0', packages=[name],
    description='Turtle Artist Python nodes', license='Apache-2.0',
    maintainer='Sidhaant', maintainer_email='student@example.com',
    install_requires=['setuptools'],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + name]),
        ('share/' + name, ['package.xml']),
        ('share/' + name + '/launch', ['launch/artist.launch.py']),
        ('share/' + name + '/config', ['config/params.yaml']),
    ],
    entry_points={'console_scripts': [
        f'{node} = turtle_artist.{node}:main'
        for node in ('shape_server', 'stats_node', 'broadcaster', 'follower')
    ]},
)
