# TODO

- [X] update the models in models/reinforcement-net to be in be .mf3 to support this features
    - [X] grid lines will be by collection like this

    ```text
        A: version
            000
            010
            000

            3 wide, 3 high
        B: version
            0000
            0110
            0000

           4 wide, 3 high 
        C: version
            0000
            0110
            0110
            0000

            4 wide, 4 high
        D: version
            000
            010
            010
            000

            3 wide, 4 high
        
        0 -> for example clear petg
        1 -> for example petg-cf
    ```
    - [X] end section must be closed by filament 0 sp it will look like

    ```text
    0000000 ... 0000000
    0011111 ... 1111100
    0000000 ... 0000000
    ```