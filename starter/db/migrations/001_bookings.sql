create table bookings (
  pitch varchar(40) not null,
  day varchar(10) not null,
  hour integer not null,
  name varchar(120) not null,
  phone varchar(20) not null,
  status varchar(10) not null,
  hold_until varchar(40),
  primary key (pitch, day, hour)
);
