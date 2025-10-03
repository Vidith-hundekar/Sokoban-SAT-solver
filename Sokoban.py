"""
Sokoban Solver using SAT (Boilerplate)
--------------------------------------
Instructions:
- Implement encoding of Sokoban into CNF.
- Use PySAT to solve the CNF and extract moves.
- Ensure constraints for player movement, box pushes, and goal conditions.

Grid Encoding:
- 'P' = Player
- 'B' = Box
- 'G' = Goal
- '#' = Wall
- '.' = Empty space
"""

from pysat.formula import CNF
from pysat.solvers import Solver

# Directions for movement
DIRS = {'U': (-1, 0), 'D': (1, 0), 'L': (0, -1), 'R': (0, 1)}

class SokobanEncoder:
    def __init__(self, grid, T):
        """
        Initialize encoder with grid and time limit.

        Args:
            grid (list[list[str]]): Sokoban grid.
            T (int): Max number of steps allowed.
        """
        self.grid = grid
        self.T = T
        self.N = len(grid)
        self.M = len(grid[0])

        self.goals = []
        self.boxes = []
        self.player_start = None

        # TODO: Parse grid to fill self.goals, self.boxes, self.player_start
        self._parse_grid()

        self.num_boxes = len(self.boxes)
        self.cnf = CNF()

    def _parse_grid(self):
        """Parse grid to find player, boxes, and goals."""
        # TODO: Implement parsing logic
        for i in range(self.N):
            for j in range(self.M):
                if(self.grid[i][j]=="P"):
                    self.player_start=[i,j]
                if(self.grid[i][j]=="B"):
                    self.boxes.append([i,j])
                if(self.grid[i][j]=="G"):
                    self.goals.append([i,j])
                

    # ---------------- Variable Encoding ----------------
    def var_player(self, x, y, t):
        """
        Variable ID for player at (x, y) at time t.
        """
        # TODO: Implement encoding scheme
        return 1+t + (self.T + 1)*(y+self.M*x)

    def var_box(self, b, x, y, t):
        """
        Variable ID for box b at (x, y) at t(ime t.
        """
        # TODO: Implement encoding scheme
        player_vars =(self.T+1)*self.N*self.M
        return player_vars+1+t+(self.T+1)*(b+self.num_boxes*(y+self.M*x))

    # ---------------- Encoding Logic ----------------
    def encode(self):
        """
        Build CNF constraints for Sokoban:
        - Initial state
        - Valid moves (player + box pushes)
        - Non-overlapping boxes
        - Goal condition at final timestep
        """
        # TODO: Add constraints for:
        # 1. Initial conditionsd -initiating initial places of player and boxes to true.
        self.cnf.append([self.var_player(self.player_start[0],self.player_start[1],0)])
        for b in range(self.num_boxes):
            self.cnf.append([self.var_box(b,self.boxes[b][0],self.boxes[b][1],0)])
            
        # 2. Player movement- if players position at (i,j) at time t then its position at t-1 can be among 5 possibilities
        for t in range(1,1+self.T):
            for i in range(self.N):
                for j in range(self.M):
                    if(self.grid[i][j]!="#"):
                        jump_to=[-self.var_player(i,j,t) ,self.var_player(i,j,t-1)]
                        for path in DIRS:
                            new_posi=i+DIRS[path][0]
                            new_posj=j+DIRS[path][1]
                            if( (0 <= new_posi < self.N) and (0 <= new_posj < self.M) and self.grid[new_posi][new_posj] != "#"):
                                jump_to.append(self.var_player(new_posi,new_posj,t-1))
                        self.cnf.append(jump_to)
                        
        # 3. Box movement (push rules) - if position of boax at (i,j) at t then it must have moved from 5 posiibilities 
        #and write 4 cases where in each case position of player at t, t-1 are fixed for the box to move in that direction
        for t in range(1, self.T + 1):
            for b in range(self.num_boxes):
                for i in range(self.N):
                    for j in range(self.M):
                        if self.grid[i][j] != "#":
                            clause = [-self.var_box(b, i, j, t), self.var_box(b, i, j, t-1)]
                            for direction in DIRS:
                                d_i, d_j = DIRS[direction]
                                prev_i, prev_j = i - d_i, j - d_j  
                                push_i, push_j = prev_i - d_i, prev_j - d_j 
                                if (0 <= prev_i < self.N and 0 <= prev_j < self.M and 0 <= push_i < self.N and 0 <= push_j < self.M and self.grid[prev_i][prev_j] != "#" and self.grid[push_i][push_j] != "#"): 
                                    clause.append(self.var_box(b, prev_i, prev_j, t-1))
                                    self.cnf.append([ -self.var_box(b, i, j, t),-self.var_box(b, prev_i, prev_j, t-1),self.var_player(prev_i, prev_j, t)])
                                    self.cnf.append([ -self.var_box(b, i, j, t),-self.var_box(b, prev_i, prev_j, t-1),self.var_player(push_i, push_j, t-1)])                                    
                            
                            self.cnf.append(clause)
                            
        # 4. Non-overlap constraints
        # player and box cannot lie in the same cell where wall is present
        for t in range(self.T + 1):
            for i in range(self.N):
                for j in range(self.M):
                    if(self.grid[i][j]=="#"):
                        self.cnf.append([-self.var_player(i,j,t)])
                        for b in range(self.num_boxes):
                            self.cnf.append([-self.var_box(b,i,j,t)])
        #2 boxes cannot lie in the same cell
            for b in range(self.num_boxes):
                for i in range(self.N):
                    for j in range(self.M):
                        self.cnf.append([-self.var_box(b,i,j,t),-self.var_player(i,j,t)])
        # player and box cannot lie in the same cell
            for i in range(self.N):
                for j in range(self.M):
                    for b1 in range(self.num_boxes):
                        for b2 in range(b1+1,self.num_boxes):
                            self.cnf.append([-self.var_box(b1,i,j,t),-self.var_box(b2,i,j,t)])
            
        # 5. Goal conditions- all boxes must lie in the goals respectively
        for b in range(self.num_boxes):
            final_pos_b=[]
            for g in self.goals:
                final_pos_b.append(self.var_box(b,g[0],g[1],self.T))
            self.cnf.append(final_pos_b)
             
        # 6. Other conditions
        #player must be present and in exactly one cell
        for t in range(self.T+1):
            player_t=[]
            for i in range(self.N):
                for j in range(self.M):
                    player_t.append(self.var_player(i,j,t))
                    for x in range(self.N):
                        for y in range(self.M):
                            if(i!=x or j!=y):
                                self.cnf.append([-self.var_player(i,j,t),-self.var_player(x,y,t)])
            self.cnf.append(player_t)
        #each box must be present in exactly one cell
            for b in range(self.num_boxes):
                box_t=[]
                for i in range(self.N):
                    for j in range(self.M):
                        box_t.append(self.var_box(b,i,j,t))
                        for x in range(self.N):
                            for y in range(self.M):
                                if(i!=x or j!=y):
                                    self.cnf.append([-self.var_box(b,i,j,t),-self.var_box(b,x,y,t)])
                self.cnf.append(box_t)
        return self.cnf

def decode(model, encoder):
    """
    Decode SAT model into list of moves ('U', 'D', 'L', 'R').

    Args:
        model (list[int]): Satisfying assignment from SAT solver.
        encoder (SokobanEncoder): Encoder object with grid info.

    Returns:
        list[str]: Sequence of moves.
    """
    N, M, T = encoder.N, encoder.M, encoder.T

    # TODO: Map player positions at each timestep to movement directions
    #from timestamp at t,t-1 calculating whether it moved up or down or right or left
    pos = [None]*(T + 1)
    for var in model:
        if var > 0: 
            for t in range(T + 1):
                for x in range(N):
                    for y in range(M):
                        if var == encoder.var_player(x, y, t):
                            pos[t] = [x, y]
    directions = []
    for t in range(1, T + 1):
        if pos[t-1] and pos[t]:
            prev_x, prev_y = pos[t-1]
            curr_x, curr_y = pos[t]            
            if curr_x - prev_x == -1 and curr_y - prev_y == 0:
                directions.append('U')
            elif curr_x - prev_x == 1 and curr_y - prev_y == 0:
                directions.append('D')
            elif curr_x - prev_x == 0 and curr_y - prev_y == -1:
                directions.append('L')
            elif curr_x - prev_x == 0 and curr_y - prev_y == 1:
                directions.append('R')
                
    
    return directions
            


def solve_sokoban(grid, T):
    """
    DO NOT MODIFY THIS FUNCTION.

    Solve Sokoban using SAT encoding.

    Args:
        grid (list[list[str]]): Sokoban grid.
        T (int): Max number of steps allowed.

    Returns:
        list[str] or "unsat": Move sequence or unsatisfiable.
    """
    encoder = SokobanEncoder(grid, T)
    cnf = encoder.encode()

    with Solver(name='g3') as solver:
        solver.append_formula(cnf)
        if not solver.solve():
            return -1

        model = solver.get_model()
        if not model:
            return -1

        return decode(model, encoder)


